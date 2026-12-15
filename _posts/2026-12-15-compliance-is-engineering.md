---
layout: post
title: "Compliance is engineering: from a written rule to a working check"
subtitle: "On turning requirements into behavior we can test and maintain"
date: "2026-12-15T11:06:00-08:00"
pillar: security
audience: [engineers, tech-leads, security-and-compliance-curious-readers]
tags: [security, cryptography, engineering, compliance]
devices:
  - "Cross-platform software build and release workflows, not a device-configuration tutorial"
  - "Applicable controls and validation depend on the product, environment, and requirement"
crosspost:
  substack: false
  linkedin: false
canonical_url: https://imtiazmashal.github.io/writing/compliance-is-engineering/
description: "What cryptographic refactoring can teach us about policy-as-code, useful evidence, and the maintenance automation cannot remove."
---
I once refactored cryptographic code to meet a US federal cybersecurity requirement, then validated it across CPU architectures and virtual machines.

That sentence sounds like it belongs in a compliance report. But the work it describes belongs just as much in an engineering conversation: changing code, checking behavior, and making sure the result holds up in the environments where it needs to run.

A requirement might arrive in a document. Meeting it can mean changing the software.

That's the part of compliance I want to talk about.

## A requirement has to become something real

"Compliance" can sound like a separate activity that happens after the interesting work. Build the thing, hand over some evidence, get a sign-off.

There is paperwork involved. There are also people whose expertise is interpreting requirements, and that work matters. But a document can't encrypt a drive, restrict access to a database, or make a software build repeatable.

Someone has to translate the requirement into a behavior the system actually has.

Take a simple example: only authorized people should be able to access sensitive information. That sounds straightforward until you start building it. Who decides who is authorized? Where is that decision enforced? What happens when someone changes roles? How do you know an old permission was removed?

Those are design questions. They involve identity, data, testing and ownership.

They are engineering questions.

A US executive order on cybersecurity helped put software supply chains and secure development practices under greater scrutiny, particularly in federal purchasing. It wasn't a universal rulebook for every company. But it brought a useful question into sharper focus: how do you demonstrate that the way you build software deserves trust?

## Solve it once, then make it usable

There is a useful instinct in forward-deployed engineering: get close enough to the people doing the work to understand where it gets difficult. Build something that works in their environment. Then look for the parts that could help someone else.

The last step matters. A clever solution that only its creator can operate is still a dependency on one person.

What would it take for another team to pick it up? Clear inputs. Sensible defaults. Results they can understand. A way to ask for help when the situation doesn't fit.

That's the kind of automation I find interesting: accessible, repeatable and adaptable, without depending on everyone becoming an expert in everything underneath it.

Compliance gives us a practical place to apply that idea.

## What that could look like

Imagine a midsize company with a rule that storage holding sensitive information must not be publicly accessible.

Instead of asking someone to inspect every change by hand, engineers turn the agreed requirement into a check that runs before infrastructure is deployed. That's *policy-as-code*: expressing a suitable rule in a form software can evaluate.

Now suppose a proposed change fails that check.

An agent could examine the relevant configuration, work out what needs attention and propose a correction in a pull request. It could also explain the change in language the person reviewing it can follow.

The agent helps with the investigation. It doesn't get to decide that the requirement no longer matters.

Separate automated checks run again against the proposed correction. An authorized person reviews it. The workflow retains the relevant code revision, test results and approval records, instead of leaving someone to reconstruct the evidence months later.

Checks against the deployed environment can help catch later changes, too. Checking a deployment plan isn't the same as knowing the live system still matches it.

The same principle applies to software dependencies. A software bill of materials, or SBOM, provides an ingredient list. An agent might help investigate where an affected component is used, but the inventory alone doesn't repair it or prove the product is safe.

The useful outcome isn't "an AI says we're compliant." It's a workflow that makes a specific requirement easier to implement, check and maintain.

## The agent needs a system around it

An agent can examine a problem, choose tools and propose a change. A *harness* is the software around it that manages how the work runs: what information it receives, which tools it can use, how progress is saved and how results are checked.

Think of the difference between asking someone to "sort this out" and giving them a defined task, the right workspace, appropriate access and a clear way to show they're finished.

For our storage example, that means access to the relevant configuration, not unrestricted production credentials. It means a place to test a proposed change and a stopping point where a person takes over.

Written instructions aren't enough. Telling an agent not to change a required check is different from preventing it from bypassing that check. Permissions and review gates need enforcement outside the agent's own judgment.

And not every step needs AI. A fixed rule often belongs in a conventional automated check. The agent earns its place where interpreting context or investigating a problem is useful.

## Repeatable doesn't mean identical

The goal isn't for an agent to produce exactly the same words or code every time. It's for the workflow to apply consistent requirements and produce results people can verify.

Accessible means another team can use it without the original builder sitting beside them. It doesn't mean everyone gets access to sensitive information.

Agile means the workflow can change as the needs change: small, reviewed updates to the rules, instructions and tools, checked before wider rollout. It doesn't mean skipping the safeguards.

Making it deployable also means explaining how to configure it, who owns it and what to do when it cannot complete the work.

The goal isn't to automate one person's expertise out of existence. It's to turn that expertise into a workflow other people can use, verify and improve.

## Automation needs someone looking after it

A check can run perfectly and still check the wrong thing.

Maybe the rule was incomplete. Maybe the system changed and the check didn't. Maybe a reassuring dashboard covers only part of what the team thinks it covers.

Automation makes a process repeatable. It doesn't automatically make it right.

Algorithms age. Standards move. Dependencies go stale. The evidence you collect has to stay relevant to the software you actually run.

The agents and harnesses need maintenance, too. Changes to a model, tool or instruction can change behavior. Before rolling them out, teams need to evaluate whether the workflow still handles ordinary tasks, ambiguous requests and situations where it should stop.

That means maintaining the controls, reviewing permissions and revisiting assumptions. It means making exceptions visible, assigning someone to resolve them, and knowing which questions still need human judgment.

It also means remembering that compliance and security aren't synonyms. Meeting a defined set of requirements is useful. It isn't a guarantee that every risk has been addressed.

## Build something you can keep healthy

The way I think about compliance is less as a finish line and more as a maintenance responsibility.

Can we explain the requirement? Can we show where the system enforces it? Can we tell when that stops being true?

Good engineering makes those questions easier to answer.

The document still matters. So does the audit. But the work between them is where a requirement becomes something people can rely on.

Compliance isn't separate from building the thing well.

Done thoughtfully, it's part of how you keep it that way.

---

### Sources

- [NIST: Improving the Nation's Cybersecurity](https://www.nist.gov/itl/executive-order-14028-improving-nations-cybersecurity)
- [CISA: Secure by Design](https://www.cisa.gov/securebydesign)
- [Open Policy Agent: Policy-as-code concepts](https://www.openpolicyagent.org/docs)
- [Anthropic: Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)
- [OpenAI: Harness engineering](https://openai.com/index/harness-engineering/)
