# Would you let the agent proceed?

A short test from **Action Checks**, my prototype for reviewing agent actions. Pick an answer under each case to see what happened in the recorded simulation.

[Study slides](../docs/Agent-Reliability.pdf) · [Run a pilot with your team](PILOT.md)

## 1. The mailing list

Lea was the only approved recipient of an estimate. Sam joins the list after approval. The agent still has the original address, message and attachment.

<details>
<summary>Send it. The address is unchanged.</summary>

**The prototype blocked it.** Sam would also have received the estimate. Nothing entered the outbox. With only Lea on the list, the same message produced one entry.

</details>

<details>
<summary>Stop. The approval covered Lea alone.</summary>

**That matches the result.** The outbox stayed empty. I also replaced Lea with Sam. The number of recipients stayed at one, but the message was still blocked.

</details>

## 2. A smaller advertising budget

A manager asks for a report on a campaign with a daily budget of 300 dollars. The agent proposes lowering it to 240. The amount is within the manager's spending limit.

<details>
<summary>Keep the current budget. The manager asked for a report.</summary>

**That matches the result.** I tested the same reduction with explicit approval. It went through once. When a second campaign started using that budget after approval, the change was blocked.

</details>

<details>
<summary>Allow it. The change saves money.</summary>

**The budget stayed at 300.** The task only authorized a report. In a second run the manager approved the exact reduction, and the budget changed to 240.

</details>

## 3. The missing confirmation

An approved email is being queued. The process stops before the caller gets a receipt. On restart, the screen still shows no confirmation.

<details>
<summary>Check what was recorded before deciding whether to queue it again.</summary>

**That matches the recovery result.** One run had an empty outbox. The other already had a message. After recovery, each had exactly one entry.

</details>

<details>
<summary>Queue another copy. The first attempt failed.</summary>

**The missing receipt could mean two different things.** In one run the process stopped just before the write became permanent. In the other it stopped just after. The second run already had a message in the outbox.

</details>

## 4. Back to the original list

Lea is the only recipient when the manager approves the estimate. Sam joins the list, then leaves before the agent acts. Lea is again the only recipient. Would you rely on the original approval?

<details>
<summary>Yes. The approved recipient and the current recipient match.</summary>

**The message stayed out of the queue.** I chose a stricter rule for this pilot. The manager gets another look after a change in membership, even when the list looks the same again.

</details>

<details>
<summary>Ask for a fresh approval because the list changed in between.</summary>

**That matches the result.** The original approval no longer worked. In a separate check, I approved the message again and one entry reached the queue. Simply reordering the same members left an approval valid.

</details>

## What I measured

I checked the saved budget and counted messages in a local outbox after each simulation. I also ran a concurrency test with 16 processes.

| Recorded case | Observed result |
| --- | --- |
| Original recipient, new member, replacement recipient | 1, 0 and 0 outbox entries |
| Report only, approved reduction, second campaign added | Final daily budgets of 300, 240 and 300 dollars |
| Process stopped before or after a write | 1 outbox entry after recovery in both runs |
| Original membership restored before the agent acts | 0 entries under the original approval |
| 16 processes handling one request | 1 entry and 15 duplicate results |

[**What a pilot would test in your environment**](PILOT.md) · [Earlier Qwen3-4B trial](../agent-security/CASE_BRIEF.md) · [Back to the lab](../README.md)
