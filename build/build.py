#!/usr/bin/env python3
"""Multi-platform plugin builder.

Assembles a platform-specific plugin distribution from:

  1. the shared source payload  (src/plugin/)          -> dist/<platform>/plugins/tableau/
  2. a per-platform overlay     (platforms/<platform>/overlay/) -> dist/<platform>/

Overlay files are written after the payload and therefore win on any collision
(that's how a platform swaps in its own manifest, README, hooks, etc.).

Templating is opt-in and lazy: a file whose name ends in ".j2" is rendered with
Jinja2 using the platform's vars.yaml (the ".j2" suffix is stripped in output).
Every other file is copied verbatim, so binary assets and JSON/XML resources are
never passed through the template engine. If no ".j2" files exist for a target,
the build runs with the Python standard library alone.

A platform's vars.yaml may list `exclude:` globs (relative to src/plugin/) for
payload files that platform doesn't ship. A glob that matches a directory drops
everything under it.

`extra_plugins:` in vars.yaml names plugins built beside plugins/tableau/. Each
gets only its listed `skills` and shared `files` under plugins/<name>/, and the
tableau plugin ships every other skill. A template names an extra plugin's tool
as `{{ "<server key>__<tool>" | tool }}`, which renders the full name the host
gives that tool, so the literal name stays greppable in the source.

`--variant` builds a renamed copy for local development that can be installed
next to the published plugin without colliding with it (see VARIANTS):

  prod  what ships: hosted mcp.tableau.com            -> dist/<platform>/
  test  hosted test.mcp.tableau.com                   -> dist/<platform>-test/
  stage hosted stage.mcp.tableau.com                  -> dist/<platform>-stage/
  dev   a local tableau-mcp checkout over stdio       -> dist/<platform>-dev/
        (TABLEAU_MCP_DIR from this repo's .env, overridable in the host env)

`--slim` builds a size-reduced copy for hosts with package limits, from the
platform's `slim:` block in vars.yaml (-> dist/<platform>-slim/). It keeps the
published names, adds the `slim.exclude` globs, keeps only the newest
`slim.keep_latest_schemas` schema versions, drops catalog.json entries whose
files no longer ship, strips XSD indentation if `slim.strip_xsd_indent`, and
fails if a non-image file exceeds `slim.max_file_kib`.

A platform whose host has no plugin format, only standalone skills installed
apart from the MCP connector (e.g. Amazon Quick), sets a `skills_package:`
block instead. Each skill lands in dist/<platform>/<skills_package.dir>/<skill>/
with every shared file it uses (references, scripts) copied inside it and its
links repointed there, so a skill folder stands alone. The folders are also
zipped into dist/<platform>/<skills_package.zip>. The overlay (setup guide,
connector config) still lands at dist/<platform>/.

Templates get `shipped_skills`, the names of the skills that ship on the
platform, so prose can mention a sibling skill only where it exists.

Usage:
    python3 build/build.py                 # build every platform under platforms/
    python3 build/build.py openai          # build only the named platform(s)
    python3 build/build.py --zip claude    # also write dist/claude-tableau.zip
    python3 build/build.py --check openai  # fail if dist/ is stale vs a fresh build
    python3 build/build.py --variant dev openai
    python3 build/build.py --slim claude   # -> dist/claude-slim/
    python3 build/build.py quick           # standalone skills -> dist/quick/
"""

from __future__ import annotations

import argparse
import filecmp
import json
import posixpath
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
SRC_PAYLOAD = ROOT / "src" / "plugin"
PAYLOAD_DEST_SUBPATH = Path("plugins/tableau")  # where the shared payload lands in a dist
PLATFORMS_DIR = ROOT / "platforms"
DIST_DIR = ROOT / "dist"

# Never copied into a distribution.
EXCLUDE_NAMES = {".DS_Store"}
# Any path containing one of these components (or matching a suffix) is skipped.
EXCLUDE_DIRS = {"__pycache__", "tests"}
EXCLUDE_SUFFIXES = (".pyc",)

TEMPLATE_SUFFIX = ".j2"

# Local-development variants. Each gets its own plugin name and MCP server key:
# hosts key MCP servers by name (Codex skips a second plugin server with the
# same name), so a variant sharing the published names would shadow, or be
# shadowed by, the marketplace install.
VARIANTS = {
    "prod": None,
    "test": {"label": "Test", "url": "https://test.mcp.tableau.com"},
    "stage": {"label": "Stage", "url": "https://stage.mcp.tableau.com"},
    "dev": {"label": "Dev", "stdio": True},
}
# MCP server configs a variant repoints, relative to the dist root: the plugin's,
# or a standalone connector config on hosts without plugins.
MCP_CONFIG_PATHS = (PAYLOAD_DEST_SUBPATH / ".mcp.json", PAYLOAD_DEST_SUBPATH / "mcp.json",
                    Path("connector/mcp.json"))
# Per-developer settings (git-ignored). TABLEAU_MCP_DIR there becomes the dev
# variant's default checkout.
DOTENV = ROOT / ".env"


def load_dotenv(path: Path) -> dict:
    """Parse KEY=VALUE lines; blank lines and # comments are skipped."""
    values = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.removeprefix("export ").partition("=")
                values[key.strip()] = value.strip().strip("'\"")
    return values


def dev_server_command() -> str:
    """Shell command for the dev variant's stdio server.

    The host plugin cache, not this repo, is where the server runs, so the
    checkout comes from TABLEAU_MCP_DIR in the host's environment, falling back
    to the one in .env baked in at build time. dotenv only looks in the cwd,
    which the host picks, so node loads the checkout's .env; variables already
    set (TRANSPORT) win over it.
    """
    default = load_dotenv(DOTENV).get("TABLEAU_MCP_DIR")
    if default:
        default = str(Path(default).expanduser())
        if any(c in default for c in '"$`\\}'):
            sys.exit(f"error: TABLEAU_MCP_DIR in {DOTENV} has characters the shell would expand")
        if not (Path(default) / "build" / "index.js").exists():
            log(f"warning: {default}/build/index.js not found; run `npm run build` there")
        checkout = f'${{TABLEAU_MCP_DIR:-{default}}}'
    else:
        checkout = '${TABLEAU_MCP_DIR:?set TABLEAU_MCP_DIR (in .env or the environment)}'
    return f'dir="{checkout}"; exec node --env-file="$dir/.env" "$dir/build/index.js"'


def log(msg: str) -> None:
    print(msg)


def load_vars(platform_dir: Path) -> dict:
    """Load platform variables from vars.yaml (only imported if it exists)."""
    vars_file = platform_dir / "vars.yaml"
    if not vars_file.exists():
        return {}
    try:
        import yaml  # lazy: only needed when a platform actually defines vars
    except ImportError:
        sys.exit(
            f"error: {vars_file} exists but PyYAML is not installed.\n"
            f"       pip install -r build/requirements.txt"
        )
    data = yaml.safe_load(vars_file.read_text()) or {}
    if not isinstance(data, dict):
        sys.exit(f"error: {vars_file} must contain a top-level mapping")
    return data


def full_tool_name(variables: dict, name: str) -> str:
    """`TableauDesktop__list-instances` -> the name the host gives that tool."""
    server, sep, tool = name.partition("__")
    if not sep or server not in variables["tool_prefixes"]:
        raise ValueError(f"'{name}' is not <server key>__<tool> for an extra plugin's server")
    return variables["tool_prefixes"][server] + tool


def render_template(text: str, variables: dict, src: Path) -> str:
    """Render a Jinja2 template string (lazy import; StrictUndefined catches typos)."""
    try:
        from jinja2 import Environment, StrictUndefined
    except ImportError:
        sys.exit(
            f"error: {src} is a .j2 template but Jinja2 is not installed.\n"
            f"       pip install -r build/requirements.txt"
        )
    env = Environment(
        undefined=StrictUndefined,
        autoescape=False,           # this is markdown/JSON, not HTML
        keep_trailing_newline=True,
        trim_blocks=True,           # a standalone {% %} line leaves no blank line
        lstrip_blocks=True,         # ...and no leading indentation either
    )
    env.filters["tool"] = lambda name: full_tool_name(variables, name)
    return env.from_string(text).render(**variables)


def emit_file(src: Path, dest: Path, variables: dict) -> str:
    """Copy or render one file into place. Returns 'render' or 'copy'."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.name.endswith(TEMPLATE_SUFFIX):
        rendered = render_template(src.read_text(), variables, src)
        out = dest.with_name(dest.name[: -len(TEMPLATE_SUFFIX)])
        out.write_text(rendered)
        shutil.copymode(src, out)
        return "render"
    shutil.copy2(src, dest)
    return "copy"


def matches(rel: PurePosixPath, globs) -> bool:
    """Whether a glob matches `rel` or one of the directories it sits in."""
    return any(path.match(g) for g in globs for path in (rel, *list(rel.parents)[:-1]))


def copy_tree(src_root: Path, dest_root: Path, variables: dict,
              exclude: tuple[str, ...] = (), include: tuple[str, ...] | None = None
              ) -> tuple[int, int]:
    """Emit every file under src_root into dest_root (recursively).

    `exclude` and `include` hold globs matched against each file's path
    relative to src_root. With `include`, only matching files are emitted.
    """
    copied = rendered = 0
    for src in sorted(p for p in src_root.rglob("*") if p.is_file()):
        if src.name in EXCLUDE_NAMES or src.name.endswith(EXCLUDE_SUFFIXES):
            continue
        if EXCLUDE_DIRS.intersection(src.relative_to(src_root).parts):
            continue
        rel = src.relative_to(src_root)
        posix = PurePosixPath(rel.as_posix())
        if matches(posix, exclude) or (include is not None and not matches(posix, include)):
            continue
        result = emit_file(src, dest_root / rel, variables)
        if result == "render":
            rendered += 1
        else:
            copied += 1
    return copied, rendered


def dev_checkout() -> str:
    """The tableau-mcp checkout the Desktop dev variant runs, from .env."""
    checkout = load_dotenv(DOTENV).get("TABLEAU_MCP_DIR")
    if not checkout:
        sys.exit(f"error: set TABLEAU_MCP_DIR in {DOTENV}")
    return str(Path(checkout).expanduser())


def mcp_server_config(variant: dict, original: dict, env_passthrough: bool) -> dict:
    """The MCP server definition a variant uses in place of the published one."""
    if "command" in original:
        # node, not sh -c, so the dev build also runs on Windows.
        if not variant.get("stdio"):
            return original
        entry = Path(dev_checkout()) / "build" / "index.desktop.js"
        if not entry.exists():
            log(f"warning: {entry} not found; run `npm run build:desktop` there")
        return {**original, "command": "node", "args": [entry.as_posix()]}
    if not variant.get("stdio"):
        return {**original, "url": variant["url"]}
    config = {
        "command": "sh",
        "args": ["-c", dev_server_command()],
        "env": {"TRANSPORT": "stdio"},
    }
    if env_passthrough:
        config["env_vars"] = ["TABLEAU_MCP_DIR"]
    return {"type": "stdio", **config} if original.get("type") == "streamable-http" else config


def rewrite_json(path: Path, edit) -> None:
    data = json.loads(path.read_text())
    edit(data)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def apply_variant(dist: Path, name: str, variant: dict, server_keys: dict,
                  env_passthrough: bool) -> None:
    """Rename the built plugins, their marketplace and MCP servers, and repoint the servers.

    `server_keys` maps each built plugin dir (relative to `dist`) to its
    variant's MCP server key.
    """
    suffix, label = f"-{name}", f" ({variant['label']})"

    def relabel(node) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "displayName" and isinstance(value, str):
                    node[key] = value + label
                else:
                    relabel(value)
        elif isinstance(node, list):
            for item in node:
                relabel(item)

    def edit_marketplace(data: dict) -> None:
        data["name"] += suffix
        for plugin in data["plugins"]:
            plugin["name"] += suffix
        relabel(data)

    def edit_manifest(data: dict) -> None:
        data["name"] += suffix
        relabel(data)

    def edit_mcp(server_key: str):
        def edit(data: dict) -> None:
            (original,) = data["mcpServers"].values()
            data["mcpServers"] = {server_key: mcp_server_config(variant, original, env_passthrough)}
        return edit

    for path in (dist / ".agents/plugins/marketplace.json",
                 dist / ".claude-plugin/marketplace.json",
                 dist / ".grok-plugin/marketplace.json"):
        if path.exists():
            rewrite_json(path, edit_marketplace)
    for plugin, server_key in server_keys.items():
        for path in (dist / plugin / "plugin.json",
                     dist / plugin / ".codex-plugin/plugin.json",
                     dist / plugin / ".claude-plugin/plugin.json",
                     dist / plugin / ".grok-plugin/plugin.json"):
            if path.exists():
                rewrite_json(path, edit_manifest)
        configs = MCP_CONFIG_PATHS if plugin == PAYLOAD_DEST_SUBPATH else (
            plugin / ".mcp.json", plugin / "mcp.json")
        for config in configs:
            if (dist / config).exists():
                rewrite_json(dist / config, edit_mcp(server_key))


SCHEMA_VERSION_RE = re.compile(r"^(\d{4})_(\d+)$")  # resources/schemas/<YYYY_R>/


def prune_schemas(plugin_dir: Path, keep: int) -> None:
    """Keep only the newest `keep` version dirs in each skill's resources/schemas/."""
    for schemas in sorted(plugin_dir.glob("skills/*/resources/schemas")):
        versions = []
        for entry in schemas.iterdir():
            m = SCHEMA_VERSION_RE.match(entry.name)
            if not (m and entry.is_dir()):
                # A renamed or stray entry must not silently ship or vanish.
                sys.exit(f"error: unexpected entry in {schemas}: {entry.name}")
            versions.append(((int(m[1]), int(m[2])), entry))
        versions.sort()
        dropped = versions[:-keep] if keep else versions
        for _, entry in dropped:
            shutil.rmtree(entry)
        kept = ", ".join(e.name for _, e in versions[len(dropped):])
        log(f"  {schemas.relative_to(plugin_dir)}: kept {kept} (dropped {len(dropped)})")


def prune_catalog(plugin_dir: Path) -> None:
    """Drop catalog.json entries whose files no longer ship."""
    for catalog in sorted(plugin_dir.glob("skills/*/resources/catalog.json")):
        resources = catalog.parent
        total = kept = 0

        def edit(data: dict) -> None:
            nonlocal total, kept
            total = len(data["resources"])
            data["resources"] = [r for r in data["resources"]
                                 if (resources / r["path"]).is_file()]
            kept = len(data["resources"])

        rewrite_json(catalog, edit)
        log(f"  {catalog.relative_to(plugin_dir)}: kept {kept} of {total} entries")


def strip_xsd_indent(plugin_dir: Path) -> None:
    """Drop leading whitespace from every line of each shipped schema.

    Line numbers stay the same, so validator errors still point at the right
    schema line. Only comment and documentation text changes; the build fails
    if any element or attribute would.
    """
    for xsd in sorted(plugin_dir.glob("skills/*/resources/schemas/*/*.xsd")):
        before = xsd.read_bytes()
        after = b"\n".join(line.lstrip() for line in before.split(b"\n"))
        structure = [[(e.tag, e.attrib) for e in ET.fromstring(text).iter()]
                     for text in (before, after)]
        if structure[0] != structure[1]:
            sys.exit(f"error: stripping indentation would change {xsd}")
        xsd.write_bytes(after)
        log(f"  {xsd.relative_to(plugin_dir)}: {len(before):,} -> {len(after):,} bytes")


# The Claude directory's per-file cap doesn't apply to images and fonts.
SIZE_CAP_EXEMPT_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp",
                            ".ttf", ".otf", ".woff", ".woff2")


def check_file_sizes(dist: Path, max_kib: int) -> None:
    """Fail if a non-image file in the dist is bigger than `max_kib`."""
    over = [p for p in sorted(dist.rglob("*"))
            if p.is_file() and not p.name.lower().endswith(SIZE_CAP_EXEMPT_SUFFIXES)
            and p.stat().st_size > max_kib * 1024]
    if over:
        sizes = "\n".join(f"  {p.relative_to(dist)} ({p.stat().st_size:,} bytes)" for p in over)
        sys.exit(f"error: files over the {max_kib} KiB slim cap:\n{sizes}")


def skill_names(shipped) -> list[str]:
    """Names of the skills whose SKILL.md (or SKILL.md.j2) passes `shipped(rel)`."""
    names = []
    for skill in sorted(p for p in (SRC_PAYLOAD / "skills").iterdir() if p.is_dir()):
        for entry in ("SKILL.md", "SKILL.md" + TEMPLATE_SUFFIX):
            if (skill / entry).exists() and shipped(PurePosixPath("skills", skill.name, entry)):
                names.append(skill.name)
                break
    return names


# A relative path that climbs out of its file's directory, e.g. the
# ../../references/search.md in a SKILL.md link or the
# <skill-dir>/../../scripts/run_python.py in a command. A sentence's closing
# period isn't part of the path.
UP_PATH_RE = re.compile(r"(?<![\w.])(?:\.\./)+[\w.-][\w./-]*(?<!\.)")


def localize_skill(staged: Path, skill: str, dest: Path, companions: dict) -> list[str]:
    """Copy one rendered skill to `dest` with the shared files it uses inside it.

    `staged` is the rendered payload. A path out of the skill to a payload file
    (references/search.md, scripts/run_python.py) is rewritten to a copy of that
    file at the same relative path inside the skill. `companions` maps a shared
    file to others it needs beside it that no link names (run_python.py reads
    requirements.txt from two levels up). Returns the shared files pulled in.
    """
    skill_rel = f"skills/{skill}"
    shutil.copytree(staged / skill_rel, dest)
    shared = set()
    for path in sorted(p for p in dest.rglob("*") if p.is_file()):
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue  # binary
        file_dir = posixpath.join(skill_rel, path.parent.relative_to(dest).as_posix())

        def localize(m: re.Match) -> str:
            target = posixpath.normpath(posixpath.join(file_dir, m[0]))
            if target.startswith("../") or target.startswith(skill_rel + "/"):
                return m[0]  # outside the payload, or still inside this skill
            if target.startswith("skills/"):
                sys.exit(f"error: {skill_rel}: '{m[0]}' points into another skill, "
                         f"which a standalone skill can't reach")
            if not (staged / target).is_file():
                return m[0]
            shared.add(target)
            return posixpath.relpath(posixpath.join(skill_rel, target), file_dir)

        localized = UP_PATH_RE.sub(localize, text)
        if localized != text:
            path.write_text(localized)

    for rel in list(shared):
        shared.update(companions.get(rel, ()))
    for rel in sorted(shared):
        out = dest / rel
        if out.exists():
            # The skill's own file would be silently replaced, or shadow the shared one.
            sys.exit(f"error: {skill_rel}/{rel} exists; it collides with shared {rel}")
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged / rel, out)
    return sorted(shared)


def build_skills_package(dist: Path, variables: dict, exclude: tuple[str, ...]) -> Path:
    """Write each shipped skill as a standalone folder under dist/<dir>/. Returns that dir."""
    spec = variables["skills_package"]
    skills_dir = dist / spec["dir"]
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp)
        copy_tree(SRC_PAYLOAD, staged, variables, exclude)
        for skill in variables["shipped_skills"]:
            shared = localize_skill(staged, skill, skills_dir / skill, spec.get("companions") or {})
            log(f"  {spec['dir']}/{skill}" + (f": + {', '.join(shared)}" if shared else ""))
    return skills_dir


def plugin_version(platform_dir: Path) -> str | None:
    """The version in the platform's tableau plugin manifest, if it has one."""
    plugin = platform_dir / "overlay" / PAYLOAD_DEST_SUBPATH
    for manifest in (plugin / ".claude-plugin/plugin.json", plugin / "plugin.json"):
        if manifest.exists():
            return json.loads(manifest.read_text())["version"]
    return None


def drop_marketplace_entries(dist: Path, plugin_dirs: tuple[str, ...]) -> None:
    """Remove the plugins sourced from `plugin_dirs` from the build's marketplace manifests."""
    def source(entry: dict) -> str:
        src = entry["source"]
        return posixpath.normpath(src if isinstance(src, str) else src["path"])

    def edit(data: dict) -> None:
        data["plugins"] = [p for p in data["plugins"] if source(p) not in plugin_dirs]
    for path in (dist / ".agents/plugins/marketplace.json",
                 dist / ".claude-plugin/marketplace.json"):
        if path.exists():
            rewrite_json(path, edit)


def build_platform(platform: str, out_root: Path = DIST_DIR, variant: str = "prod",
                   slim: bool = False) -> Path:
    platform_dir = PLATFORMS_DIR / platform
    if not platform_dir.is_dir():
        sys.exit(f"error: unknown platform '{platform}' (no {platform_dir})")

    variables = load_vars(platform_dir)
    variables.setdefault("platform", platform)
    slim_spec = variables.get("slim") if slim else None
    if slim and not slim_spec:
        sys.exit(f"error: platform '{platform}' has no slim: block in vars.yaml")

    spec = VARIANTS[variant]
    variant_suffix = spec["label"] if spec else ""
    server_key = "Tableau" + variant_suffix
    if spec and variables.get("mcp_prefix"):
        # Skills address tools by server key on hosts with a fixed prefix.
        variables["mcp_prefix"] = f"mcp__{server_key}__"

    extras = {} if slim else variables.get("extra_plugins") or {}
    variables["tool_prefixes"] = {
        extra["server_key"]: variables["extra_tool_prefix"].format(
            plugin=plugin + (f"-{variant}" if spec else ""),
            server=extra["server_key"] + variant_suffix)
        for plugin, extra in extras.items()}
    variables["plugin_version"] = plugin_version(platform_dir)

    name = platform if not spec else f"{platform}-{variant}"
    dist = out_root / (f"{name}-slim" if slim else name)
    if dist.exists():
        shutil.rmtree(dist)

    exclude = tuple(variables.get("exclude", ()))
    if slim_spec:
        exclude += tuple(slim_spec.get("exclude", ()))
    extra_skills = tuple(f"skills/{skill}" for extra in (variables.get("extra_plugins") or {}).values()
                         for skill in extra["skills"])
    exclude += extra_skills
    variables["shipped_skills"] = skill_names(
        lambda rel: not matches(rel, exclude))

    if "skills_package" in variables:
        # The setup guide names the connector and, for a remote variant, its URL.
        variables["variant_label"] = f" ({spec['label']})" if spec else ""
        variables["server_key"] = server_key
        if spec:
            variables["mcp_url"] = spec.get("url")  # None: dev runs over stdio

        # 1. standalone skills -> dist/<platform>/<skills_package.dir>/<skill>/
        skills_dir = build_skills_package(dist, variables, exclude)
        # 2. platform overlay (setup guide, connector config) -> dist/<platform>/
        c2, r2 = copy_tree(platform_dir / "overlay", dist, variables)
        if spec:
            apply_variant(dist, variant, spec, {PAYLOAD_DEST_SUBPATH: server_key},
                          bool(variables.get("mcp_env_passthrough")))
        # 3. the skill folders, zipped -> dist/<platform>/<skills_package.zip>
        write_zip(skills_dir, dist / variables["skills_package"]["zip"], dist.name)
        shown = dist.relative_to(ROOT) if dist.is_relative_to(ROOT) else dist
        log(f"[{dist.name}] skills: {len(variables['shipped_skills'])} | "
            f"overlay: {c2} copied, {r2} rendered -> {shown}")
        return dist

    # 1. shared payload -> dist/<platform>/plugins/tableau/
    c1, r1 = copy_tree(SRC_PAYLOAD, dist / PAYLOAD_DEST_SUBPATH, variables, exclude)
    if slim_spec:
        if "keep_latest_schemas" in slim_spec:
            prune_schemas(dist / PAYLOAD_DEST_SUBPATH, int(slim_spec["keep_latest_schemas"]))
        prune_catalog(dist / PAYLOAD_DEST_SUBPATH)
        if slim_spec.get("strip_xsd_indent"):
            strip_xsd_indent(dist / PAYLOAD_DEST_SUBPATH)

    # 2. each extra plugin's skills and shared files -> dist/<platform>/plugins/<name>/
    base_exclude = tuple(g for g in exclude if g not in extra_skills)
    for plugin, extra in extras.items():
        include = tuple(f"skills/{skill}" for skill in extra["skills"]) + tuple(extra.get("files", ()))
        c, r = copy_tree(SRC_PAYLOAD, dist / "plugins" / plugin, variables, base_exclude, include)
        c1, r1 = c1 + c, r1 + r

    # 3. platform overlay -> dist/<platform>/ (root); overrides payload on collision
    overlay = platform_dir / "overlay"
    c2 = r2 = 0
    if overlay.is_dir():
        skipped = tuple(f"plugins/{plugin}" for plugin in variables.get("extra_plugins") or {}
                        if plugin not in extras)
        c2, r2 = copy_tree(overlay, dist, variables, skipped)
        if skipped:
            drop_marketplace_entries(dist, skipped)

    if spec:
        server_keys = {PAYLOAD_DEST_SUBPATH: server_key}
        server_keys.update({Path("plugins", plugin): extra["server_key"] + variant_suffix
                            for plugin, extra in extras.items()})
        apply_variant(dist, variant, spec, server_keys,
                      bool(variables.get("mcp_env_passthrough")))

    if slim_spec and "max_file_kib" in slim_spec:
        check_file_sizes(dist, int(slim_spec["max_file_kib"]))

    shown = dist.relative_to(ROOT) if dist.is_relative_to(ROOT) else dist
    log(f"[{dist.name}] payload: {c1} copied, {r1} rendered | "
        f"overlay: {c2} copied, {r2} rendered -> {shown}")
    return dist


def write_zip(src_dir: Path, out: Path, label: str) -> Path:
    """Zip the contents of src_dir (not the dir itself) to `out`.

    Entries are sorted with a fixed timestamp so the zip is reproducible.
    """
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(p for p in src_dir.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(path.relative_to(src_dir).as_posix(),
                                   date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = (path.stat().st_mode & 0o777) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, path.read_bytes())
    shown = out.relative_to(ROOT) if out.is_relative_to(ROOT) else out
    log(f"[{label}] zip -> {shown}")
    return out


def zip_plugin(dist: Path) -> Path:
    """Zip the built plugin dir (manifest at the zip root) for upload/submission."""
    return write_zip(dist / PAYLOAD_DEST_SUBPATH,
                     dist.parent / f"{dist.name}-{PAYLOAD_DEST_SUBPATH.name}.zip", dist.name)


def discover_platforms() -> list[str]:
    return sorted(
        p.name for p in PLATFORMS_DIR.iterdir()
        if p.is_dir() and (p / "overlay").exists()
    )


def dirs_equal(a: Path, b: Path) -> bool:
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return False
    return all(dirs_equal(a / sub, b / sub) for sub in cmp.common_dirs)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build platform plugin distributions.")
    ap.add_argument("platforms", nargs="*", help="platform(s) to build (default: all)")
    ap.add_argument("--check", action="store_true",
                    help="build to a temp dir and fail if dist/ differs from it")
    ap.add_argument("--zip", action="store_true",
                    help="also zip each built plugin to dist/<platform>-tableau.zip")
    ap.add_argument("--variant", choices=VARIANTS, default="prod",
                    help="local-development variant to build (default: prod)")
    ap.add_argument("--slim", action="store_true",
                    help="size-reduced build from the platform's slim: vars "
                         "(-> dist/<platform>-slim/)")
    args = ap.parse_args()

    targets = args.platforms or discover_platforms()
    if not targets:
        sys.exit("error: no platforms found under platforms/")

    if args.check:
        ok = True
        for platform in targets:
            with tempfile.TemporaryDirectory() as tmp:
                # Build into a scratch dir, leaving dist/ untouched, and compare.
                fresh = build_platform(platform, out_root=Path(tmp), variant=args.variant,
                                       slim=args.slim)
                staged = DIST_DIR / fresh.name
                if not (staged.exists() and dirs_equal(staged, fresh)):
                    log(f"[{platform}] CHECK FAILED: dist is stale")
                    ok = False
        sys.exit(0 if ok else 1)

    for platform in targets:
        dist = build_platform(platform, variant=args.variant, slim=args.slim)
        if args.zip:
            if (dist / PAYLOAD_DEST_SUBPATH).is_dir():
                zip_plugin(dist)
            else:
                log(f"[{dist.name}] --zip skipped: not a plugin build")


if __name__ == "__main__":
    main()
