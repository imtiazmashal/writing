---
layout: post
title: "Security is just health for devices, even laptops get check-ups"
subtitle: "What a security chip can tell us, and who decides what happens next"
date: "2026-12-07T16:51:00-08:00"
pillar: security
audience: [curious-non-experts, nonprofit-it-admins, school-and-clinic-it-admins]
tags: [security, attestation, device-trust]
devices:
  - "Supported Windows 11 Pro, Enterprise, or Education PCs with TPM 2.0 or Microsoft Pluton"
  - "Microsoft Intune-managed, with Microsoft Entra Conditional Access configured"
crosspost:
  substack: false
  linkedin: false
canonical_url: https://imtiazmashal.github.io/writing/how-your-laptop-proves-its-healthy/
description: "A friendly Windows walkthrough from security chip to access decision, and why evidence is different from permission."
---
# Security is just health for devices, even laptops get check-ups

You open your laptop, sign in, and try to reach a work document. You have the right password. You approve the sign-in on your phone. You are, by every reasonable measure, you.

But there is another question at the door.

Not just: who are you?

Also: what are you bringing in with you?

A legitimate account can still be used from a device that doesn't meet an organization's security requirements. So, in some workplaces, your laptop has to do a little explaining of its own.

I work on the Windows side of this. Everything here is already public; I'm just putting it in non-corporate speak.

> **Does this apply to my device?**
>
> This explanation covers Windows 11 Pro, Enterprise and Education PCs with TPM 2.0, including supported devices where Microsoft Pluton provides that TPM functionality. The PCs are managed with Microsoft Intune, with Microsoft Entra Conditional Access configured to require device compliance.
>
> Windows 11 Home, unmanaged personal devices and older hardware without TPM 2.0 are outside this essay's scope. Simply having Windows 11 or a security chip doesn't mean this whole setup is in use.
>
> Apple, Android and ChromeOS have their own security hardware and device-verification mechanisms. Those aren't interchangeable versions of the Windows process described here.

## The story starts before you sign in

By the time you see your desktop, your computer has already done quite a lot. Firmware has run. Software has loaded to start Windows. The pieces responsible for protecting everything else have had to get started themselves.

That raises an awkward question: if we want to know whether a computer started in an expected state, should we just ask the computer?

Imagine someone checking their own ID and announcing that it looks fine.

We need something stronger than that.

A TPM, short for Trusted Platform Module, provides a hardware-backed place to protect cryptographic keys and hold security measurements. It isn't necessarily a separate chip on the motherboard. On supported PCs, Microsoft's Pluton security processor can provide TPM functionality from within the main processor package.

The useful part isn't the shape of the hardware. It's having a foundation for evidence that is harder for ordinary software to tamper with.

## A record of how the computer started

As the PC starts, a process called *measured boot* records information about important parts of that startup. Think of the measurements as cryptographic fingerprints: compact values that change when the things being measured change.

The TPM helps protect a chained record of those measurements. A corresponding log describes what was measured.

This is different from *Secure Boot*. Secure Boot checks signatures to help prevent untrusted startup software from running. Measured boot records what happened so it can be evaluated.

One helps enforce the rules at startup. The other helps produce evidence about that startup.

Neither is a promise that nothing bad can ever happen afterward.

The next step is *attestation*. The device sends boot evidence, backed by the TPM, to a verification service. That service checks the evidence and produces a report about security properties of the device's startup.

Your laptop is no longer just saying, "Trust me."

It is presenting something another party can check.

## Evidence isn't the same as permission

Here is the distinction that makes the rest of the system easier to understand: the security hardware doesn't decide whether you can open a work document.

The organization sets the requirements.

Microsoft Intune evaluates the device against its configured compliance policies. Depending on those policies, checks can include whether Secure Boot is enabled, whether the drive is encrypted, and whether the operating system meets a minimum version. Some checks use health-attestation evidence; others use different device information.

Then Microsoft Entra Conditional Access can use the resulting compliance status when deciding whether to allow access to a protected application.

In the doorway analogy, attestation helps check the laptop's credentials. Compliance asks whether those credentials satisfy the building's rules. Conditional Access applies the entry policy.

Those are separate jobs. Owning a capable laptop doesn't automatically connect them. Someone has to configure the policies and the requirement to enforce them.

For a school protecting student records or a nonprofit protecting donor information, that separation matters. Knowing who signed in is important. Knowing whether their device meets the organization's requirements answers a different question.

## What "healthy" actually means

The title makes this sound a little more absolute than it is.

A compliant device isn't certified harmless. It meets a particular set of requirements, based on the information available when those checks were made. Boot measurements describe startup, not every moment that follows. Device information and compliance decisions also take time to refresh.

This doesn't replace software updates, malware protection, thoughtful access policies or the people maintaining them.

What it adds is a way to ask for evidence instead of relying only on a successful sign-in.

I like that distinction. So much of security gets described as a wall: you're either inside or outside. This is a more specific conversation.

Who are you? What device are you using? What can we actually verify about it?

Your password helps answer the first question.

Your laptop has a part in answering the others.
