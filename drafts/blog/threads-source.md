# Threads source text, @dbr0vskyi.lives (extracted 2026-12-05 from the owner's signed-in Chrome)

The profile holds exactly three threads (Replies tab: "No replies yet."). Text copied as shown on threads.com.

## Thread 1: 5 November 2025, 20:30 UTC, 10 posts, topic "Software Engineering"
https://www.threads.com/@dbr0vskyi.lives/post/DQsDBd_grd2

1/10 The way you’re writing software is outdated, and so are you. No, vibe-coding won’t replace it. But saying 'AI is a waste of time' is just cutting yourself off from learning how to use it right. Here’s why you need to adapt:

2/10 The way we write software has already changed. Remember the good old days? Not punch cards, assembler, or BASIC - 10 years ago: just text editors, manual configs, and endless searches for best practices. IDEs and CLIs helped, but the workflow stayed the same.

3/10 Now - it’s different. We’re automating once time-consuming tasks: exploring codebases, generating implementation plans, writing complex E2E tests, creating documentation, and more. The goal might eventually be to replace us (by AGI, which could replace others, too), but for now, it’s about freeing us for high-level, challenging work.

4/10 Prompts and agents are becoming part of our SDLC and core artifacts. Before starting a project, you’ll plan which system prompts, roles, and AI tools to use - it’s the new infrastructure. You’ll document architecture and business logic for spec-driven development - to be used as context. This is the new normal.

5/10 AI-assisted engineering isn’t vibe-coding. Vibe-coding is 'Do it for me, I don’t care (know) how.' AI-assisted engineering is careful delegation - like mentoring a junior: explain the task, provide context, and verify the outcome.

6/10 When I work on tasks where I lack skills, I slow down. Why? Because I need to understand the AI’s solution and challenge it. No understanding = no commits. This is why engineering skills are more critical than ever.

7/10 Imagine a junior developer without supervision. That’s what happens when you rely on AI without the skills to guide it. The future isn’t about replacing (all) engineers - it’s about making them better at delegation and problem-solving.

8/10 I’ve noticed something interesting: managers adopt AI and vibe-coding faster than developers. Why? They know how to delegate and understand the cost of not automating routine tasks. Developers need to catch up - or risk being left behind.

9/10 This is the last wake-up call for anyone who missed the previous ones. The future is here, whether you like it or not. It won’t solve all your problems, but it will change them. The question is: will you adapt or resist?

10/10 I believe tough times are ahead for the job market, but I’m inspired by what’s happening. The problems we’ll solve will be different - and more interesting. Will be glad to hear your thoughts and 'agree to disagree'.

## Thread 2: 6 February 2026, 17:49 UTC, 5 posts, topic "AI Threads" (shown as 02/06/26, US date order)
https://www.threads.com/@dbr0vskyi.lives/post/DUbOhxLgntB

1/5 The software engineering problem of ~~tomorrow~~ today isn't the creation of software. It is the creation of reliable, solid, bulletproof automated pipelines for creating software.
We’re one step away from full SDLC automation. Once requirements are clear and the architecture is reviewed, the modern engineer’s role shifts: You review the architecture, you set up the automation pipeline (ha, the easy part, you say), and you audit the artifacts the pipeline produces.

2/5 How do you build this automation pipeline? I don’t have the full blueprint yet, but I can share some insights (after shooting myself in the foot a couple of times).
What I know for sure is that you need two things: constraints and closed feedback loops. These are pure engineering tasks.

3/5 "Closing the feedback loop" means providing a reliable signal for your AI/Agents.
As soon as the AI can evaluate the result of its work - a failed test, a passed test, a UI element appearing, or an API returning 200 OK - it can handle the iteration without you. You are just setting the goal.
Your task: Understand your "manual" pipeline deeply. Automate it bottom-up, step-by-step, and identify the gaps where the loop needs to be closed.

4/5 Setting constraints.
Constraints have always been important, but they are critical with AI. This "T9 on steroids" cannot natively differentiate responsibilities between docs, code modules, or services unless you explicitly define the boundaries.
If you don't set constraints, you end up with leaky abstractions, accidental coupling, and docs that describe specific edge cases rather than architectural patterns. Your job is to know how to set those guardrails effectively.

5/5 I haven't invented anything new here, these ideas have existed for a long time. We’re just getting back to the roots.
CS fundamentals will be in higher demand than ever, but manual coding? It’s dead. You aren't a factory worker anymore. You are building automated factories and maintaining them. Your new challenge is creating automated systems guided by expert oversight.

## Thread 3: 4 December 2026, 14:48 UTC, 5 posts, topic "AI Threads"
https://www.threads.com/@dbr0vskyi.lives/post/Dgh9LK5Avcj

1/5 A while ago I wrote that the real problem isn't creating software but building reliable pipelines that create it, and that you need two things for that: constraints and closed feedback loops.
Well, here's what it turned into: tempergraph.dev
Chaining model calls was never the hard part. Trusting the result is.
[link card: tempergraph.dev, "tempergraph: tempered rails for AI workflows"]

2/5 So I built a framework where good practice is the default and works the same across teams. You don't have to hope everyone remembers it.
The constraints and the feedback loops, in practice:
– define what a good result is before the first step runs
– check every step: rules where rules can decide, an independent judge where they can't
– record every run, so a workflow gets better instead of just getting rerun

3/5 Speed you can't trust isn't speed. If every result needs a full review, you drown in reviews and the gain is gone.
Blind trust isn't the answer either. You need to know where your attention is actually needed. That's what the gates do: they settle what rules and judges can, and bring you only what needs you.

4/5 And it doesn't care what runs your steps. It's an executor-agnostic engine, so you don't have to throw away what you already have:
– build your own workflows on top of your current tools
– plug it into your existing solution
– or run it standalone with ready-made workflows, ours or ones shared by others

5/5 The plan: temper a workflow on your own machine until it needs you less and less, then move it into the pipeline.
And no, these aren't pretty made-up numbers. Everything on the site comes from real runs, and the records are public.
P.S. Repo: github.com/dbr0v…
If you like the idea, give it a ⭐ Star to support it and hit 👁 Watch to get updates. Improvements land daily.
[link card: github.com, "GitHub - dbr0vskyi/tempergraph: Tempered rails for AI workflows: state the good outcome first, check every step against it, and temper the workflow over repeated runs."]
