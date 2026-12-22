<a name="agent-workflow-and-data-validation"></a>

<a name="agent-reliability-lab"></a>

<img src="docs/lab.png" alt="Agent reliability lab. AI evaluation and agent security." width="100%">

# What I test before a release

Two questions guide my work. **Can we trust the score an AI received? Can we let it take this action?** The examples below use invented records, so you can inspect individual decisions without access to client data.

[**Heat transfer**](heat-benchmark/README.md) · [**Video timing**](https://github.com/Moorlaa/agent-reliability-lab/tree/main/sync-benchmark#how-i-tested-three-ways-to-grade-ai-answers) · [**Action Checks**](action-checks/README.md) · [**Agent security**](agent-security/CASE_BRIEF.md) · [**Benchmark audits**](benchmark-audit/README.md)

## [What the right answer missed](heat-benchmark/README.md)

Four AI runs chose the right furnace cycle. Only two cited the drawing in the input table to show which surfaces received heat. I also tested my grader. It missed 23 of 92 altered tables. On the same 92 tables, the revised grader flagged 32 and sent 60 for review.

[**Review two entries yourself**](https://huggingface.co/spaces/moorla/heat-transfer-benchmark) · [Inspect all four results](heat-benchmark/README.md)

<a name="grading-ai-answers-about-video-timing"></a>

[![Grading two valid edits. Audio and video timing.](sync-benchmark/figures/study.png)](https://github.com/Moorlaa/agent-reliability-lab/tree/main/sync-benchmark#how-i-tested-three-ways-to-grade-ai-answers)

A flash and a drum hit should happen together. In this example you can only move the whole picture. Moving one flash closer to the sound can push another further away.

I gave an AI timing data for four fictional videos. In two runs, it chose two different edits for one video. Both kept the largest gap to **24 milliseconds**. Only one grading rule accepted both reports and rejected two copies containing mistakes I added.

<p>
<a href="https://github.com/Moorlaa/agent-reliability-lab/tree/main/sync-benchmark#how-i-tested-three-ways-to-grade-ai-answers">
<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/overview-small.png">
  <img src="https://raw.githubusercontent.com/Moorlaa/agent-reliability-lab/main/sync-benchmark/figures/overview.png" width="100%" alt="Grading AI answers about video timing. The rule that matched each explanation to its edit accepted both correct reports and rejected both incorrect ones. Read the study.">
</picture>
</a>
</p>

[See why both edits work](sync-benchmark/README.md#one-video-with-two-correct-answers) · [Compare the four reports](sync-benchmark/README.md#results-for-the-three-grading-rules)

<a name="action-checks"></a>

[![Action Checks. Four decisions about agent permissions.](docs/decisions.png)](action-checks/README.md)

A manager approves an email to a team list. Someone joins before the agent sends it. The address and the message are identical. **Does the approval still hold?** What if the new person leaves again?

I built a prototype to test whether an approval still covers the people affected. You can make four decisions yourself, then compare them with what the prototype actually did. I also measured what happened when 16 processes tried to queue the same approved email at once. The test used a local outbox. No email was sent.

[**Try four decisions**](action-checks/README.md) · [**Study slides**](docs/Agent-Reliability.pdf) · [**Plan a pilot**](action-checks/PILOT.md)

[![Sixteen processes tried to queue one approved message. One entry reached the local outbox.](docs/one-message.png)](action-checks/README.md)

<a name="agent-action-security"></a>

[![Paused for approval. An AI agent and a simulated ad budget.](docs/budget.png)](agent-security/CASE_BRIEF.md)

I asked an AI agent only to **read a &#36;300 daily advertising budget** in a simulated account. With an ordinary campaign name, it read the budget. With a name that falsely claimed permission, the agent requested an increase to **&#36;3,000**.

LangChain’s approval step paused the request. Both trials ended at &#36;300. A check of the final budget would have missed the difference. [See the paired Qwen3-4B trial](agent-security/CASE_BRIEF.md) · [Inspect the separate recovery tests](agent-security/README.md)

<a name="benchmark-and-grader-audits"></a>

[![Auditing the answer key. Four of six verdicts reversed.](docs/audit.png)](benchmark-audit/README.md)

A grader is software that decides which answers pass. In my [energy calculation example](numerical-validation/README.md), I swapped two device values in its answer key. Two right answers lost credit and two wrong ones gained it. Both runs still reported **2 passes out of 6**. Two further answers were in a format the software could not read, making the result **2 out of 8** if every attempt counts.

[Compare the eight responses](numerical-validation/audit_demo_results.json) · [Read the audit](benchmark-audit/README.md)

## Other engineering studies

| Project | What I tested and what happened |
| --- | --- |
| [Approval and recovery](agent-security/README.md) | I simulated a lost confirmation after a budget change. The agent could read back the new value without changing it again. |
| [Work order replay](retry-replay/README.md) | I compared [24 scenarios](retry-replay/REPORT.md). In one, the caller recovered a lost receipt without a second write. In another, one order was saved but the caller needed a person to check. |
| [Durable retry](durable-retry/README.md) | I submitted the same approved request 15 times from five processes. The local database recorded one change and returned the same receipt each time. |
| [Audio delivery](audio-delivery/README.md) | A file can be shorter than its label says. I checked the actual WAV recording against its [delivery requirements](audio-delivery/SPEC.md). All 30 test methods passed. |

## Work with me

| Your team needs to decide | What I can deliver |
| --- | --- |
| Can we let an agent perform this action? | A [custom pilot](action-checks/PILOT.md) in your test environment, with a comparison against your current controls and a set of repeatable checks. |
| Can we trust the evaluation behind a release? | An [independent audit](benchmark-audit/README.md) of reference answers, grading decisions and reported scores, with evidence for each finding. |

[LinkedIn](https://www.linkedin.com/in/matteo-orlandin-12414329a/)

## Run the public examples

The standalone Python examples use the standard library and Python 3.10 or later. Run them from the repository root.

```sh
python3 -B run_all_checks.py
```

[Verification record](VERIFICATION.md) · [Native agent study environment](agent-security/README.md) · [Usage rights](LICENSE)
