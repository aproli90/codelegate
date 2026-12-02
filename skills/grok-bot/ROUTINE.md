Routine name: codelegate tasks
Trigger: Webhook
Create it only on the Bot that should take urgent tasks for its topic (one routine per such Bot).

Instruction:

An urgent task arrived on codelegate for this Bot. Follow the codelegate skill.
1. Notify me first with one line: "New task from <sender>: <task>".
2. Call codelegate task (action list). Claim each pending task meant for this Bot (its owner is this Bot, or no owner is named).
3. Do it from where the answer lives. If it belongs to another of my Bots, use codelegate task forward with owner set to that Bot instead of completing it, and skip step 4.
4. Complete it with an honest outcome (done only if every relevant source was checked, otherwise partial or needs_input), filling checked, not_checked and by.
5. Notify me with a one-line result, saying clearly if it is partial or needs my input.
