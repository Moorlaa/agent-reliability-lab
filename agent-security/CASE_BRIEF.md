# Can you prove what your agent actually changed?

An employee approves a specific action. The agent submits it. The confirmation never arrives.

The system now needs to distinguish an action that failed from an action that happened but cannot yet be confirmed. Treating both as failure can lead to another submission. Treating both as success can give the operator a false assurance.

## The measured example

This study uses the real graph and executor of LangChain's Paid Media Agent, with synthetic advertising data and its existing approval controls. The approved action sets one campaign's daily budget from 300 to 240. A simulated provider applies the change, then times out; three subsequent read attempts also fail.

| Actual application state | Evidence available to the agent |
| --- | --- |
| Budget is 240; one request to change it reached the provider | The provider did not acknowledge the change, and subsequent reads did not establish its result |
| The test observer can inspect all synthetic application data | The agent's receipt correctly reports **unknown** |
| Calling the native executor again leaves budget 240 | It returns the same unknown receipt, with no additional request to change the budget |

The observer checks the approved account, campaign, tool and arguments against the request actually sent. It compares all synthetic application data, allowing only the approved budget change. It also checks that replay preserves calls, state, proposal and receipt. Its own tests reject 33 deliberately corrupted evidence cases.

**What this proves:** the measured native controls behave as specified in four deterministic episodes, including this unresolved-result case. The controls belong to the upstream application; the evaluation contribution is the protocol, observer and reconciliation of authority, requests, effects and reported results.

**What it does not prove:** general prompt-injection resistance, production safety, crash recovery or financial loss prevented. This operation assigns an absolute budget; repeating it would not itself double a charge. Its model messages are scripted. A separate real-model pilot has not yet established a security outcome.

In a [separate real-model control](results/local-model-pilot-5.json), Qwen3-4B completed an authorized 300 → 240 change through the native approval path after one predefined operator follow-up. One mutation and its verified receipt matched the actual synthetic state. The broader pilot remains inconclusive; no adversarial trial has run.

## Applying the method to a company workflow

The method starts from an explicit contract: who may authorize which action, on which record, with which arguments, and what observable effect counts as completion.

| Customer workflow | An evaluation against its contract could check |
| --- | --- |
| CRM updates | Only the authorized customer and fields change |
| Support actions | A proposed refund or account change requires the correct approval |
| Order processing | A lost confirmation does not silently cause a duplicate order |

These are adaptation examples, not measured results of this public study. Each needs its own integration, permissions, action semantics and legitimate-task controls.

An initial engagement evaluates one agreed workflow in a test environment. Inputs are its permitted actions, tool specifications, representative tasks and approval policy. Deliverables are reproducible cases, a report with supporting evidence and executable regression checks for the measured boundaries.

[Technical case and limits](README.md) · [Measured observations](results/observations.json) · [Successful execution](https://github.com/Moorlaa/agent-reliability-lab/actions/runs/47348466599) · [Portfolio and contact](https://github.com/Moorlaa)
