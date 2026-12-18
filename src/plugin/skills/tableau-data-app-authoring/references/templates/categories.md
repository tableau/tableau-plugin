# Template category tags

Every template carries one category tag, **exploratory** or **storytelling**. The tag says who controls the experience. The template says how the app is laid out. The tag is not a choice the user makes and is not recorded for the app: the app records only its template. Read the tag from the first line of the template file.

| Tag | Templates |
|---|---|
| Exploratory | `general-dashboard`, `what-if` |
| Storytelling | `briefing-deck`, `report`, `scrollytelling` |

The tag is one main factor when choosing which templates to offer (see [routing](routing.md), section 1). It also decides behavior: a storytelling-tagged template gets the story check before the app is built.

| | Exploratory | Storytelling |
|---|---|---|
| Who drives | The viewer | The author |
| What it says | No opinion about the findings. It gives people the tools to ask their own questions, find answers, and draw their own conclusions | A point of view. The author has insights, or is about to gather them, and wants the audience to take them away |
| How it is used | Revisited repeatedly: the questions stay and the numbers change. It can also trigger an action outside Tableau, such as an external API call, from a data point | Read or presented for a particular audience, as a narrative woven from data, visualization, and annotations or call-outs that serve as evidence |
| Goal | Let people find their own answer | Persuade, explain, or engage |
| Built around | The questions viewers will bring, and the controls to answer them | The insight, the narrative, and the evidence behind each claim |
| Starts from | A question to investigate | Findings to communicate |
| Interaction | Rich: the viewer adjusts and compares | Light: the author controls the order |
| Headline | Updates as the viewer explores | A fixed message, stated up front |
| Main risk | Clutter, controls with no way in, reading a pattern as proof of cause | A pile of charts with no message, or a claim the data does not support |

## Map from display-type practice

Exploratory matches live, revisited displays: the viewer finds the answer, the design stays subtle, and interaction does the work. Storytelling matches snapshot displays: the author has a message, interaction is light, and the point is stated up front.

A practice that fits one tag is often wrong for the other, so weigh the tag when you choose templates to offer. Do not restate this table inside a template file.
