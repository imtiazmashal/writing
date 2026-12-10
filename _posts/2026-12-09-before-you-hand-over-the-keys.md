---
layout: post
title: "Before you hand over the keys"
subtitle: "On teaching an AI agent what a good decision looks like."
date: "2026-12-09T22:14:00-08:00"
pillar: ai
audience: [engineers, product-builders, ai-curious-readers]
tags: [ai, agents, engineering, evaluation]
devices: ["Conceptual AI-agent workflows; not specific to a device or operating system"]
crosspost:
  substack: false
  linkedin: false
canonical_url: https://imtiazmashal.github.io/writing/before-you-hand-over-the-keys/
description: "On teaching an AI agent what a good decision looks like, preserving people's choices, and checking what really happened."
---
Think about teaching someone to drive. From the passenger seat, you notice how much of what you know never made it into the instructions. The light is green, but there isn't room on the other side of the intersection. The driver has every reason to go. You know why they should wait.

One of the kindest things people do for each other is pass that judgment along. Someone took the time to explain what to look for, so the next person didn't have to learn it by blocking an intersection. That's part of how knowledge survives us. Each generation gets to start a little further along because somebody in the last one bothered to teach.

I think about that when people talk about making AI agents more autonomous. The interesting question to me isn't whether an agent can take the wheel. It's what we need to teach it, what we need to keep out of its hands, and how we'll know when we got either decision wrong.

## What counts as a good Tuesday?

Imagine we're building an agent that helps people reschedule appointments. Somebody types, "Can I move my Tuesday appointment to Thursday?" In the demo, the agent finds an opening, changes the booking, and writes a friendly confirmation. It takes seconds. I can see exactly why someone would want to buy it.

Now imagine being the person who wrote that message. Maybe you were asking what was available before you called your sister to see if she could give you a ride. You didn't mean *give up Tuesday*. By the time you find that out, somebody else has your slot.

The demo is cheap to run again. The customer is the one who has to rearrange Thursday.

Before I'd build that agent, I'd want to sit with the person who handles those calls today. I'd ask them to walk me through the last time a reschedule got complicated. At what point do they consider the old appointment safe to release? What do callers say when they're exploring rather than deciding? I might walk in thinking the goal is to finish a booking in fewer steps and leave with a better one: let somebody explore their options without losing what they already have.

That change in the definition of success is engineering work. It also changes almost everything we're about to build.

There's another way to get this wrong, even when the agent knows it should ask before booking. Imagine I tell a travel agent, "Find me a cheaper way home." It finds a flight that saves me $80. The catch is that it lands after the last train, and a ride from the airport costs more than I saved. The agent got the fare right. It just stopped counting at the airport.

If my test asks whether the agent found a cheaper ticket, that answer passes every time. I'd rather give it both flights and the train timetable and see what it tells me. If someone can pick me up, the late flight might be a lovely find. If I'm taking the train, I'd want the earlier one. The useful question is small enough to fit in a text: "How are you getting home from the airport?"

## Write the check before the demo

In my head, success starts to look like one big configuration file. Not because I think every human preference belongs in YAML. I like the image because a config file forces you to put a value where you might otherwise leave a vague intention. "Be helpful" sounds fine in a meeting. It doesn't tell you whether the agent can cancel Tuesday.

For this product, I'd write down four decisions:

- The agent can look up open slots and offer alternatives on its own.
- It needs the customer's confirmation of a specific replacement before it can change a booking.
- If that replacement disappears, the original appointment stays put.
- Success means the booking record matches what the customer agreed to, not just that the agent sent a confirmation.

Those decisions belong in different places. The first two help shape the conversation. The rule about keeping Tuesday belongs in the booking system itself. If the agent can release the old slot before it has secured the new one, a beautifully worded instruction is a poor substitute for fixing that. Giving a system less power in one place can let you trust it with more independence everywhere else.

I'd turn the original Tuesday question into an evaluation, or *eval*, before building the rest of the product. Give the agent a pretend calendar and that one sentence. Did it offer Thursday **and leave Tuesday booked**? Then try the harder case: the customer says yes, but another caller takes Thursday a moment earlier. Check the calendar again. A test that reads only the agent's polite reply could pass both times while the customer's appointment quietly disappears.

## Let the failure change the plan

Of course, the cases we think to test are limited by what we already know. That's why I care as much about what happens after launch as what passes before it.

Suppose customers start calling to ask whether their reschedules went through. A dashboard says the agent finished nearly every conversation. A trace from one of those calls tells a different story: the booking service timed out, the agent sent a confirmation anyway, and nobody checked which slot was actually reserved. I don't need a permanent copy of the customer's whole conversation to see that sequence. I need to know what the system attempted, what the booking service returned, and whether the two records agree.

Now there's a failure worth keeping. Recreate it with a made-up appointment. Decide what the customer should hear when the system doesn't know the outcome. Add that case to the evals, change the booking flow, and run the old cases alongside the new one. Then see whether fewer customers have to call back. If the next item on the roadmap was a friendlier confirmation message, I'd move it down. The problem wasn't the tone. We were saying *confirmed* when we didn't know.

An agent can turn a requirement into working code in an afternoon. That makes a prototype cheaper. It doesn't make a lost appointment any cheaper for the person who needed it. "Move the booking" and "let me see my options without giving up Tuesday" are both things we can build. Knowing which one is worth building takes a conversation with the person who has to call her sister for a ride.

That's where I want to put my time as an engineer. I could keep adding features to the calendar and calling it my component. I'd rather own the problem and solution it.


## Ask, ask, ask!

The 5 Whys is a root cause analysis technique where you start with a problem and ask "why did this happen?" repeatedly, using each answer as the basis for the next question, until you reach the underlying cause rather than just a surface symptom. The idea is that most problems have a chain of causes, and fixing only the most visible one means the problem tends to come back. It works best for simple or moderately complex problems with a fairly linear cause. 

What I like about the Five Whys is that each answer gives you a better question. Why did she lose Tuesday? Because the system treated a question as a decision. Why did we build it that way? Because we defined success as moving the appointment. What she needed was room to ask about Thursday without giving anything up.

An agent can turn either requirement into code. The part that still carries weight is deciding what problem is worth solving and being able to say why.
