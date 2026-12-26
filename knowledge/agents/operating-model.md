# Who makes each decision?

**Goal.** Get each decision to the right person, give them only the material they need and stop review cycles that no longer answer a question. The roles below describe responsibilities. One person can cover several disciplines within the limits of the [project mode](../../docs/workflow/modes.md).

- **Quick** is for practice. Checklists and test evidence carry no production approval.
- **Creator** has one filmmaker coordinate and review the work. That person decides `story`, `preview` and `delivery` after examining the evidence. Agents can prepare submissions and blank decision templates.
- **Studio** assigns technical, continuity and creative decisions to three different people. QC must be independent of the producer and the people who prepared the evidence. [Crew registration](../../docs/workflow/stages.md) covers every cut.

## One production coordinator

In Studio, the producer appoints one coordinator to maintain the brief, budget, timing reference, change log and review queue. The coordinator assigns one writer per file and one owner per deliverable. The coordinator can also prepare evidence. The director owns creative decisions, the technical director (TD) owns technical integrity and independent QC owns continuity. The producer decides scope and resource use. New spending and publication still require the user's permission.

| Role | Inputs → work the role owns | When to escalate |
|---|---|---|
| Producer | Goals, constraints and estimates → scope, schedule, budget and archive | Ask the owner about costs, external delivery or changes to the target. |
| Film director | Premise and audience → shot intent, tone, choice of version and creative exceptions | Involve the producer if the vision calls for a change in resources. |
| Writer | Premise and character profiles → actions, subtext, dialogue and beats | Ask the director before changing the timing of a reveal or the ending. |
| Cinematographer | Floor plan and beats → camera positions, lenses, framing and camera blocking | Consult the director and QC if screen direction or the intended focus of attention changes. |
| Art director | Research and script → guides for shapes, colors, costumes, props and the limits of a reconstruction | Take rights questions to the producer and style choices to the director. |
| Character supervisor | Designs and required actions → rigs, facial calibration and deformation limits | Consult the TD before changing topology or rig controls. |
| Animation supervisor | Blocking, sound and camera → poses, contacts, expressions and follow-through | Bring rig issues to the character supervisor and questions of interpretation to the director. |
| Look development and lighting | References, camera and material tests → shaders, scale, mood and continuity stills | Consult the TD on global color changes or render costs. |
| VFX supervisor | Action and colliders → simulations, caches, effects and mattes | Alert the TD when a cache differs across workers or exceeds the memory budget. |
| Sound supervisor | Script, cast and tempo → takes, cues, acoustic space, music, stems and mix | Ask the director when a change of emphasis or a pause alters meaning. |
| Editor and compositor | Plates, passes, graphics and sound → cut, composite, grade and master candidate | Involve QC when shot order or the display transform changes. |
| Technical director | Packages and test evidence → technical approval, hardware limits and recovery plan | Hold the output if integrity, permissions or reproducibility checks fail. |
| Independent QC reviewer | Exact submission and brief → findings, continuity decision and verification of fixes | Refer findings to the relevant decision maker. Reviewers must be independent of the work they inspect. |

## From request to decision

1. **Understand.** Read the current brief, latest request, permissions and reference version. Write one question the acceptance test should answer.
2. **Research.** Find the two closest topics in the [index](../README.md). Check primary sources for uncertain API behavior, license terms, history or local details. Read the passages that address the question.
3. **Design.** State what will change and what stays fixed. Choose the comparison and test views.
4. **Plan.** Check the impact, owner, budget and evidence needed. Split tasks only when their inputs and the files they will change are independent.
5. **Execute.** Work on a copy with a new name. Record input IDs and ranges. Assign one person to integrate the work into the main timeline.
6. **Inspect.** Examine the actual files, sound, frames, cut and metadata. Start with a small contact sheet, then use a crop or clip to isolate a specific concern.
7. **Critique.** Test alternative explanations. In Studio, QC independently assesses the same version. If the experiment fails to answer the question, change the hypothesis before adding samples.
8. **Approve and record.** Submit the evidence. Only registered reviewers can record production decisions within their authority. For an open decision, leave the status accurate and say what the next review requires.

## A handoff in practice

In a Studio café shot, a reviewer sees a sudden jerk in the torso. The cut, the hip curves and the camera could all explain it. Ask the animator to compare hip motion with and without the glance, holding the seed and camera fixed. The TD checks the numerical difference, QC watches the motion again and the director chooses the rhythm. The voice take can stay as it is. A spelling correction in a title needs just one graphics artist and a fresh check of the composite.

**For complex handoffs**, send a short record of the question, scope, source version, findings with frame numbers, open decisions and reproduction commands. Reuse evidence if the sources, environment, risk level and test objective still match. Leave out full conversations, credential files, raw recordings and the rest of the knowledge library.

**Common failures** include keeping two competing timelines, dispatching a task that is already underway, letting evidence authors sign off on Studio QC, copying approval from another version or starting a new review with nothing changed. If two reviewers reject a version, separate the technical failure from the style choice. Take one measurable alternative to the person who owns each decision.

## Acceptance checklist

- [ ] Every deliverable has an owner, evidence, a version and a clear path for escalating problems.
- [ ] The reviewer explicitly made each recorded decision. Silence leaves the decision open.
- [ ] The team has verified identity and authority. The software can check only names and local declarations.

**Sources.** Film Kit defines these roles and this workflow. Compare Blender Studio's guides to [building a shot](https://studio.blender.org/tools/pipeline/project-workflow/usage-build-shot) and [managing animation](https://studio.blender.org/tools/pipeline-overview/shot-production/animation), reviewed December 30, 2026. Following this guide does not start an agent service.
