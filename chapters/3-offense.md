---
label: ch:offense
---

# Offense

Score goals, win games. Offense is straightforward. Using some math and mathematical models, this chapter will build a deep understanding of high-level offensive concepts, and help you develop and measure your own approach to offense.

## Efficiency is king?

If you start on offense, and never turn it over, you're guaranteed to win. Thus, turnover-free maximum efficient offense is king. **FALSE!** Well, actually _true_ that zero turnover offense guarantees a win (assuming you win the flip), but this brand of reductive thinking has resulted in overly conservative play in ultimate at every level from peewee to summer league to club nationals to the pros.

## Goals are all you need

> "Because he gets on base."
>
> --- Jonah Hill as Peter Brand, _Moneyball_

Winning requires scoring goals. The mathematically correct offensive strategy is exactly that, at every decision point simply choose the option that maximizes goals. That's it. Not much of a cosmic insight to be fair.  But most importantly, realize that _all_  other events like completing passes, turnovers, hucks, and blocks, must necessarily be secondary, only goals matter. 

```pull-quote
"…at every decision point simply choose the option that maximizes goals"
```

But don't turnovers minimize goals? Efficiency is king, right? What are these mythical offensive strategies what increase turnovers but also maximize goals?

One familiar example of a maximize goals strategy that increases turnovers, is the classic "punt and zone" strategy frequently used in super high wind games. The offense is intentionally and immediately hucking it downwind with a minimal (or zero) chance of success. The offense is choosing to turn the disc over on a huck, play defense, force a turnover, and re-take possession with much improved field position. If that sequence of events leads to more goals being scored than the any other offensive plan, then it is the _correct_ offensive strategy, completion percentage and turnovers be damned.

Hucking is another offensive strategy that increases turnovers, but more on that next.

## Fancy Math

Real life never fits the model, that's why they play the game, and that's why sports are so entertaining. BUT, with some simple mathematical modeling, we can better understand some aspects of offensive strategy, and also the associated defensive counters.

We'll use math to ask and answer questions like:

- [Huck it or work it?](#huck-or-not) → Huck more (usually)
- [What are good throws?](#feeling-the-good-throws) → More reps, and lots of rules
- [Can possession efficiency win games?](#game-efficiency) → The relative efficiency gap is what matters
- [When is a timely break?](#the-timely-break) → Break to win (duh!), but also to take half
- [Is calling "same" really better?](#the-flip) → Yes!

We'll use two simple models:

- **Per-throw** - a model where we'll consider the probability of _every_ individual throw, like hucks.
- **Per-possession** - a slightly higher-level model where we'll look at each possession as a whole, just asking did you score, or not.

### Huck or not?

Let's start with a simple experiment:

```tip-box
You can advance the disc with _short_ throws that are completed 95% of the time (only 1 in 20 is a turnover). Or, you can huck it to score with a single throw 66.6% of the time (2 out of 3 hucks are goals, and 1 is a turnover). With those odds, should you huck it?

7 _short_ throws scores $(.95)^7 = 69.8\%$ of the time → work it  
8 _short_ throws scores $(.95)^8 = 66.3\%$ of the time → ***huck it!***

So, if it takes 8 or more short throws, you're better off hucking it right away.
```

This is our per-throw model: You can huck it right away to score with probability $p_{\text{huck}}$. Or throw lots of _short_ throws with a much higher probability of $p_{\text{throw}}$.

Assuming it takes *N* short throws to score, then hucking it is better than working it if and only if:

$$
p_{\text{huck}} \geqslant (p_{\text{throw}})^N
$$

I'll say $\geqslant$, because on the mathematical edge where hucking it and working it are equal, you should _definitely_ huck it, because hucking is the milkshake that brings all the boys to the yard, gets you +100 aura, and let 'em cook.

Given the model, let's just plot some scenarios:

| Hucking vs _short_ throws |
|:---|
| ![](images/p_huck_vs_p_throw.svg) |
| Each line show the maximum "safe" number of throws $N$, before it's better to huck it, for the given the huck probability $p_{\text{huck}}$. |

| Huck table |
|:---|
| ![](images/p_huck_vs_p_throw_table.svg) |
| The same data as above, but as a table.  The "zone of hucking" is the upper left triangle, where $p_{\text{huck}}$ is high and $N \leqslant 5$. Whenever the offense needs _lots_ of throws to score, or whenever you get a really good deep look, and especially when both happen, you need to strongly consider hucking. |

Obviously, most throwers do not think they intentionally take low percentage _short_ throws.  But somewhat surprisingly, those same throwers do regularly throw self-acknowledged low percentage hucks.  After a "bad" huck, they might say things like "I knew that was a 50/50 ball" or "That's a matchup huck" or "I saw T going, so I jacked it." So it feels like they have _some_ idea of completion percentage. The math here is arguing that throwing low percentage hucks might not be bad decisions at all given the offensive conditions, and may in fact be goal-maximizing ***good*** decisions.

But to all the throwers out there: never re-judge a good decision based on a bad outcome. Good, strategic decisions are just good. The outcome has no bearing on the good-ness of the decision.

```pull-quote
"…never re-judge a good decision based on a bad outcome"
```

Hucking strategery:

- **Throw good hucks** - If you see anything that looks $66\%$ or better, you pretty much _need_ to jack it.
- **Even bad hucks can be good** - Even super bad $10\%$ hucks, can become good goal-maximizing decisions, especially when your short throw completion percentage is under extreme pressure (say high winds or lopsided matchups).
- **Maximize hucking success** - Do everything you can to push up your hucking success rate, such as trying to huck from power position, hucking with no mark, preferring backhand hucks, huck to your _best_ deep receiver, have your _best_ thrower huck, always huck to space for fast receivers, huck to mismatches, etc.
- **Huck at practice** - If you want to huck more in games, you need to huck more at practice. Throwers need to practice hucks, do hucking drills, play games with a 2-pt line with sprints for point differential, defense gets an 8<sup>th</sup> defender if you work it across midfield.

### Feeling the good throws

As a player, you need to develop a dynamic on-the-field _feel_ for completion percentages. What is $p_{\text{throw}}$ for the next throw? Can you _feel_ it in realtime as the disc moves around the field? Can you _feel_ the defensive pressure? Can you _feel_ the wind? In the end, your _throw probability sense_ becomes a big gating factor your improvement as a player, because good, talented players that throw bad throws kinda suck.

To this end, most players are taught _feeling_ in two ways:

1. **Reps** - Throwing is a high-skill aspect of ultimate. You really just need your 10k hours to become an expert, period.[^gladwell-outliers]  No short cuts to level 100 are allowed.  That said, there are plenty of 10k-hour players that are dumb as rocks when it comes to making optimal throwing decisions. Be forever a student, practice your throws often, and you'll do fine.
2. **Rules** - Lots of hueristics are often repeated to young players to help them avoid obvious experience-based bad throws.  Some of my favorites are "Never throw same third hucks" and "Don't jam it in the jam hole."  As a player, you need to understand the why, then you can experiment with the edges, and break the rules as necessairy. 

[^gladwell-outliers]: Malcolm Gladwell, _Outliers_

To level-set some of these probabilities, here are some of my _estimates_ from watching thousands of hours of elite ultimate:

- **What's a 99% throw?** - An unmarked thrower to an unmarked receiver should be 1 in 100.  One good example of this is the first pass after catching the pull. In elite ultimate, I'd guess that about 1 in 100 of those catch-to-hitch throws is a turnover. Sometime it's blocked, sometimes it's a Callahan goal, or sometimes just a throwaway, it doesn't matter.  In a tournament, one team might play 4 games a day, and say the final score is 15-10 for all games, that's 100 pulls.  Feels about right to say that once a day you witness a first pass that is a turnover in your games.
- **What's a 95% throw?** - Most dumps and swings are a turnover about 1 in 20 times.
- **What's a 90% throw?** - Most contested force-side in-cuts are a turnover about 1 in 10 times.

### Feeling the probability

But probability math is a bit weird. A $90\%$ throw does _not_ mean 9 completions and then an instant turnover. After a coin flip lands heads, you are _not due_ for tails. Here's a table showing the median ($p_{50}$) number of in-a-row throws you should expect to complete at the given $p_{\text{throw}}$ probability, and also the middle $50\%$ ($p_{25\text{-}75}$) of consecutive completions. Study this! 

| $p_{\text{throw}}$ | $p_{50}$ | $p_{25\text{-}75}$ | 
|:-------------------|---------:|------------:|
| **70%**            |        1 |         0-3 |
| **75%**            |        2 |         0-4 |
| **80%**            |        3 |         1-6 |
| **85%**            |        4 |         1-8 |
| **90%**            |        6 |        2-13 |
| **91%**            |        7 |        3-14 |
| **92%**            |        8 |        3-16 |
| **93%**            |        9 |        3-19 |
| **94%**            |       11 |        4-22 |
| **95%**            | ***13*** |  ***5-27*** |
| **96%**            |       16 |        7-33 |
| **97%**            |       22 |        9-45 |
| **98%**            |       34 |       14-68 |
| **99%**            |       68 |      28-137 |

So, for example, when $p_{\text{throw}}=95\%$, the table says to expect to complete about 13 throws in a row as the median ($p_{50}$), which means half the time, you'll complete _more_ than 13 and half the time _less_ than 13.  But, the $p_{25\text{-}75}$ range says that $25\%$ of the time you complete less than $5$ throws, and also $25\%$ of the time you complete a string of more than 27 throws. Marinate on the bottom of the range for a bit, one quarter of the time you can't complete 5 $95\%$ dumps?  That's a scary stat!

As you start to understand probability math better, you begin to _think in distributions_ instead of single values.  You'll develop a feel for _median_ ($p_{50}$) and _middle_ $\mathit{50\%}$ ($p_{25\text{-}75}$). Then, hopefully, you'll carry the distribution feeling onto the field.

Maybe dumps and swings are $96\%$, $97\%$, or higher? Maybe your throwers suck? Maybe all this probability math is bullshit! Or maybe a good offensive strategy is taking all these so-called "trivial" short throws super seriously and practicing them at practice. Did everyone on the team throw a hundred forehands and backhands this week?

The odds of completing a string of $N$ throws successfully.

| $p_{\text{throw}}$ | **5** | **6** | **7** | **8** | **9** | **10** | **11** | **12** |
|:-------------------|----:|----:|----:|----:|----:|----:|----:|----:|
| **70%**            | 17% | 12% |  8% |  6% |  4% |  3% |  2% |  1% |
| **75%**            | 24% | 18% | 13% | 10% |  8% |  6% |  4% |  3% |
| **80%**            | 33% | 26% | 21% | 17% | 13% | 11% |  9% |  7% |
| **85%**            | 44% | 38% | 32% | 27% | 23% | 20% | 17% | 14% |
| **90%**            | 59% | 53% | 48% | 43% | 39% | 35% | 31% | 28% |
| **91%**            | 62% | 57% | 52% | 47% | 43% | 39% | 35% | 32% |
| **92%**            | 66% | 61% | 56% | 51% | 47% | 43% | 40% | 37% |
| **93%**            | 70% | 65% | 60% | 56% | 52% | 48% | 45% | 42% |
| **94%**            | 73% | 69% | 65% | 61% | 57% | 54% | 51% | 48% |
| **95%**            | 77% | 74% | 70% | 66% | 63% | 60% | 57% | 54% |
| **96%**            | 82% | 78% | 75% | 72% | 69% | 66% | 64% | 61% |
| **97%**            | 86% | 83% | 81% | 78% | 76% | 74% | 72% | 69% |
| **98%**            | 90% | 89% | 87% | 85% | 83% | 82% | 80% | 78% |
| **99%**            | 95% | 94% | 93% | 92% | 91% | 90% | 90% | 89% |

This makes it pretty obvious that you need to be throwing $90{+}\%$ throws, or the odds you'll successfully complete a long string of throws sucks.  The downside is stark! The odds of completing a string of 10 $85\%$ throws is just $20\%$, but for $95\%$ throws it jumps $3{\times}$ to $60\%$. Throwing a lot of _slightly_ bad throws becomes _exponentially_ bad very quickly.

```pull-quote
…a lot of _slightly_ bad throws becomes _exponentially_ bad very quickly.
```

### Pro throwers

The Ultimate Frisbee Association[^watch-ufa] (UFA) is a professional ultimate frisbee league.  It was founded in 2012 as the American Ultimate Disc League (AUDL). They publish a truly awesome historical trove of stats[^ufa-data] available online for analysis.

[^watch-ufa]: <https://watchufa.com>
[^ufa-data]: <https://watchufa.com/league/stats>

Looking at the completion rate for short throws (aka throws excluding hucks):

| Short Throws Completion %, UFA 2021-2026 |
|:---|
| ![](images/short_throws_completion_pct.svg) |
| Over all 904 games in the UFA from 2021-2026, the game winners have a median completion percentage of $95.7\%$. Game losers are at $93.9\%$. Above each histogram plot is a small _box plot_, which shows the middle $50\%$ ($p_\text{25\text{-}75}$) as a rectangle, the median ($p_\text{50}$) as a bold line, and _whiskers_ down to $p_\text{5}$ and up to $p_\text{95}$. |

The pros are pretty much throwing $90{+}\%$ throws all the time all over the field. For pro teams to win regularly, they need to be throwing mostly $95{+}\%$ throws. Gaining just $1\%$ makes a _big_ difference, as you'll see next. Read on…

### Per-throw → per-possession

Let's stop using the per-throw model from the above sections, like [Huck or not?](#huck-or-not), and instead move to a per-possession model. In this higher-level model, we ignore individual throws, and just say that each team will either score or turn it over with each possession with probability, $p_{\text{poss}}$.

A simple way to think about connecting the two models is just assume an average yardage per throw. So, looking at a subset of the $p_{\text{throw}}$ table:

| $p_{\text{throw}}$ | **6** | **7** | **8** |
|:-------------------|----:|----:|----:|
| **80%**            | 26% | 21% | 17% |
| **85%**            | 38% | 32% | 27% |
| **90%**            | 53% | 48% | 43% |
| **91%**            | 57% | 52% | 47% |
| **92%**            | 61% | 56% | 51% |
| **93%**            | 65% | ***60%*** | 56% |
| **94%**            | 69% | 65% | 61% |
| **95%**            | 74% | ***70%*** | 66% |
| **96%**            | 78% | 75% | 72% |
| **97%**            | 83% | 81% | 78% |
| **98%**            | 89% | 87% | 85% |
| **99%**            | 94% | 93% | 92% |

If we assume a nice round number like 10 yards per throw, it would be 7 throws in a possession to score on a standard ultimate field, which feels about right. So, if a team is throwing $p_{\text{throw}}=95\%$ throws that makes the per-possession score probablity $p_{\text{poss}}=70\%$.  But look at the rapid falloff! At $p_{\text{throw}}=93\%$ throws, $p_{\text{poss}}=60\%$, $90\%$ → $p_{\text{poss}}=~50\%$, $85\%$ → $p_{\text{poss}}=~30\%$, and $80\%$ → $p_{\text{poss}}=~20\%$. Again, it's pretty obvious that you need to be throwing $90{+}\%$ throws or your per-possession scoring rate will suck!

### Possession holds and breaks

Within a single point, the offense can have zero turnovers and score on their first possession, or they can turn it over and give the defense an opportunity to break, but they might turn it over giving the offense another possession, and so on. Let's say that Team A will either score or turn it over with probability, $p_{\text{A}}$, and Team B with probability, $p_{\text{A}}$. And futhermore, that Team A _eventually_ scores when they start with possession with probability, $p_{\text{A|hold}}$, and they _eventually_ score when they start without possession (aka start on D and score a break) with probability, $p_{\text{A|break}}$. 

Then, happily, there is an exact, but _recursive_, solution for what happens within a single point of the game. We write:

$$
\begin{aligned}
p_{\text{A|hold}} &= p_{\text{A}} + (1-p_{\text{A}}) p_{\text{A|break}} \\
p_{\text{A|break}} &= (1-p_{\text{B}}) p_{\text{A|hold}}
\end{aligned}
$$

So, $p_{\text{A|hold}}$, the probability of _eventually_ scoring when starting with possession is just the sum of immediately scoring, $p_{\text{A}}$, plus turning it over, $1-p_{\text{A}}$, times eventually scoring when starting without possession. Similarly, $p_{\text{A|break}}$, the probability _eventually_ scoring without possession is the probability that the *other* team turns it over, $1-p_{\text{B}}$, times eventually scoring with possession, $p_{\text{A|hold}}$. The probabilities depend on each other, because each turnover begins a new possession, and it will continue forever until someone scores. This kind of infinite recursive decision problem is known in math as a Bellman equation.[^bellman-eq]

[^bellman-eq]: See Bellman equation <https://en.wikipedia.org/wiki/Bellman_equation>

Using a bit of algebra, we can write an exact solution given $p_{\text{A}}$ and $p_{\text{B}}$:

$$
\begin{aligned}
p_{\text{A|hold}} &= p_{\text{A}} + (1-p_{\text{A}}) (1-p_{\text{B}}) p_{\text{A|hold}} \\
p_{\text{A|hold}} &= \frac{p_{\text{A}}}{1 - (1-p_{\text{A}}) (1-p_{\text{B}})}
\end{aligned}
$$

Let's plug in some realistic numbers. Suppose Team A scores a possession at $p_{\text{A}}=70\%$ (roughly equivalent to them throwing at $p_{\text{throw}}=95\%$) and Team B scores a possession at $p_{\text{B}}=60\%$ (roughly equivalent to them throwing at $p_{\text{throw}}=93\%$).

$$
\begin{aligned}
p_{\text{A|hold}} &= \frac{0.7}{1 - (1-0.7) (1-0.6)} \\
p_{\text{A|hold}} &= 79.545\% \\
\\
p_{\text{A|break}} &= (1-0.6) 0.79545 \\
p_{\text{A|break}} &= 31.818\%
\end{aligned}
$$

As you'd expect, the odds of Team A holding ($~80\%$) are a bit _higher_ then just immediately scoring on the first possession ($p_{\text{A}}=70\%$). And the odds of Team A breaking ($~30\%$) are lower then just the odds that Team B turns it over on the first possession ($1-p_{\text{B}}=40\%$).

| Offensive Holds |
|:---|
| ![](images/eventual-score.svg) |
| The odds of an offensive hold. When your opponent is less efficient, your hold probability goes way up. Be wary that a bad opponent can mask your own poor per-possession efficiency. |

| Defensive Breaks |
|:---|
| ![](images/eventual-break.svg) |
| The odds of a defensive break. |

### Game efficiency

The per-point solution makes it easy to extend to complete game models.

Given the standard game rules of:

- Game to 15, halftime at 8
- Flip to decide who starts on offense, loser starts on offense after half
- A turnover swaps possession
- Points continue until one team scores, scorer starts the next point on defense

We can simulate millions of games to map out a matrix of game outcomes.

| Win Probability Matrix |
|:---|
| ![](images/matrix_win_pct.svg) |
| The diagonal stripes of color make it clear that the odds of winning are dominated by the difference in per-possession efficiency, the efficiency delta ($\Delta = p_{\text{A}} - p_{\text{B}}$). |

When the per-possession scoring efficiency is equal, $p_{\text{A}}=p_{\text{B}}$, the odds of winning are equal, so the main diagonal is always $50\%$ as expected. Beyond that, the other diagonal lines are mostly similar, making it clear that _possession efficiency delta_ ($\Delta = p_{\text{A}} - p_{\text{B}}$) is what matters. As $\Delta$ gets big, the odds dramatically tilt in favor of Team A.

But again, probability math is a bit weird. Given the same realistic per-possession probabilities of $p_{\text{A}}=70\%$ vs $p_{\text{B}}=60\%$, we can compute the distrubtion of final scores:

| Margin of Victory: $70\%$ vs $60\%$ |
|:---|
| ![](images/margin_of_victory_70_60.svg) |
| The simulated margin of victory for $p_{\text{A}}=70\%$ vs $p_{\text{B}}=60\%$. No ties in ultimate, so $\Delta=0$ is impossible. |

The odds of winning a $70\%$ vs $60\%$ is $75\%$ from the above win probability matrix, but looking at the margin of victory, it almost feels like the final score could be anything. The median ($p_{50}$) margin of victory is 2 points, so 15-13, but the middle $50\%$ ($p_{25\text{-}75}$) ranges from 1 to 5, so 15-14 to 15-10. There's even a $5\%$ chance you win 15-8, or lose 11-15. The key takeaway, given the broad distribution of final scores for a fixed delta ( $\Delta=10\%$), don't let a beatdown on the scoreboard mask your own poor possession efficiency on the stat sheet. You need to _stay_ efficient.


```pull-quote
…don't let a beatdown on the scoreboard mask your own poor possession efficiency…
```

fixme - better plot, median, p25-75 range.

### Halftime Math Review

Let's quickly review where we are with the math.

1. **Per-throw model** - Every throw has the same odds of completion in this model. But, if you need to throw lots and lots of them, then the odds that you score become a lot less than you expect. For example, needing to throw 7 $95\%$ throws to score, only scores $70\%$ of the time. 
2. **Hucking** - Hucking, possibly even "bad" hucks, might be a really good decision, especially when your per-throw odds are poor.
3. **Per-possession model** - Every possession has the same odds to score in this model. A simpler, higher-level model than the per-throw model. 
4. **Per-throw → per-possession** - Connect the two models by assuming it takes 7 throws to score. For example, $p_{\text{throw}}=95\%$ → $70\%$ and $p_{\text{throw}}=93\%$ → $60\%$.
5. **Game simulations** - Using the per-possession model, we can simulate the outcome of millions of games, and calculate the distribution of final scores, turnovers, clean holds, breaks, etc. For example, if $p_{\text{A}}=70\%$ and $p_{\text{B}}=60\%$, then $\text{A}$ wins $75\%$ of the time.
6. **Holy shit, Math!** - Does a $2\%$ delta ($95\%$ vs $93\%$) in throwing odds yield a $10\%$ delta ($70\%$ vs $60\%$) in per-possession scoring odds, yield a $3\times$ better ($75\%$ vs $25\%$) win rate? Yep!
7. **Bullshit Math!** - Ultimate isn't math. It's good to be a skeptic.  Still, I'd work on my throws and improving my in-game throwing efficiency.

Halftime over, the math continues…

### The flip

> "Good ol' rock. Nothing beats that!"
>
> --- Bart Simpson

The most common way to decide who receives the pull to start the game is to simultaneously flip a pair of discs and call ***same*** or ***different***. It's easy to suspect that flipping a frisbee might not be entirely fair[^flip-skyd][^flip-reddit], since a frisbee is not nearly as symmetrical as a coin. Thankfully, some quick probability algebra reveals the correct strategy _even in the face of an unfairly flipping frisbee_.

[^flip-skyd]: <https://skydmagazine.com/2011/02/heads-tails/>

[^flip-reddit]: <https://www.reddit.com/r/ultimate/comments/slrs1/frisbee_flipping_statisticsprobability/>

Given a bias of $\varepsilon$, arbitrarily applied to heads, the probability of heads is increased and tails is decreased.

$$
\begin{aligned}
p_H &= 0.5 + \varepsilon \\
p_T &= 0.5 - \varepsilon
\end{aligned}
$$

The probability of the flip landing _same_ is:

$$
\begin{aligned}
p_{HH} &= p_H \times p_H = (0.5 + \varepsilon)^2 = 0.25 + \varepsilon + \varepsilon^2 \\
p_{TT} &= p_T \times p_T = (0.5 - \varepsilon)^2 = 0.25 - \varepsilon + \varepsilon^2 \\
p_{\text{same}} &= p_{HH} + p_{TT} = 0.5 + 2 \varepsilon^2
\end{aligned}
$$

The probability of the flip landing _different_ is:

$$
\begin{aligned}
p_{HT} &= p_H \times p_T = (0.5 + \varepsilon) * (0.5 - \varepsilon) = 0.25 - \varepsilon^2 \\
p_{TH} &= p_T \times p_H = (0.5 - \varepsilon) * (0.5 + \varepsilon) = 0.25 - \varepsilon^2 \\
p_{\text{diff}} &= p_{HT} + p_{TH} = 0.5 - 2 \varepsilon^2
\end{aligned}
$$

Clearly, $p_{\text{same}} = 0.5 + 2 \varepsilon^2 > 50\%$, so always call ***same***, but don't expect a noticeable bump since the benefit is a meager $2 \varepsilon^2$. Even a huge bias of 10% (so 60% heads / 40% tails) is only 52% same vs 48% different.

| Always call ***same*** |
|:---|
| ![](images/p_same_vs_bias.svg) |
| Calling ***same*** is always in your favor, since the curve is $> 50\%$ for all values of bias, $\varepsilon$. When the bias is low (near zero), the advantage is quite small. |

### Fairing the flip

If you demand the flipping object itself be fair, you should probably just use a coin. If you must use a frisbee, you can guarantee a fair flip using Von Neumann's fairing algorithm[^fairing-algo].

[^fairing-algo]: <https://en.wikipedia.org/wiki/Fair_coin#Fair_results_from_a_biased_coin>

1. Flip twice (importantly, separately track the _first_ flip and _second_ flip)
2. If you get $HH$ or $TT$, then ignore it and try again
3. If you get $HT$ (heads first, then tails second), then call it "heads". If you get $TH$, then call it "tails"

Even with bias, $p_{HT} = p_{TH}$ is guaranteed. Deciding the pull is as simple as calling "heads" or "tails", then flipping pairs until you get a valid outcome. Notably, while fairness is assured, a quick result is not. You might flip and discard a few times.

### Flip Value

Using the same per-possession probability model as above, we can simulate games (games to 15, half at 8) to determine how much winning the flip _adds_ to your win probability. The answer depends on how efficient you and your opponent are. The more efficient, the bigger the boost you get to win probability by winning the flip and starting on offense. At the limit, if both teams play perfect offense, you can _only_ win by winning the flip, thus the win probability boost is $+100\%$ when $p_{\text{A}}=100\%$ and $p_{\text{B}}=100\%$. But, it is highly non-linear, so given realistic per-possession probabilities, the boost is tiny, $\sim1\%$ or less.

| Value of the Flip |
|:---|
| ![](images/flip_value_matrix.svg) |
| Using realistic per-possession probabilities of Team A with $p_{\text{A}}=70\%$ and Team B with $p_{\text{B}}=60\%$, the boost is just a measly $+1.2\%$. |

### Game theory optimal ultimate

I like to think of all of this math as game theory optimal (GTO) ultimate. Optimal math often bumps up against _typical_ human behavior, human assumptions, and human intuition.

1. Humans are awful at making quick decisions about any non-linear math.[^kahneman-thinking]
    1. For example: "A bat and a ball cost $1.10 in total. The bat costs $1.00 more than the ball. How much does the ball cost?" → Your brain is probably screaming 10¢ at you, but that's wrong!
2. Humans are consistently shown to be overly conservative in games. Again and again, the optimal math recommends more aggressive play.
    1. After hundreds of years of chess, and chess theory, the last ~10 years of AI chess solvers strongly favor attacking, sacrifices, and aggressive play.[^stockfish][^alpha-zero]
    2. The same has happened in Go, an even more ancient and complex game.[^alpha-go]
    3. Same for the StarCraft 2 video game bot developed by Google DeepMind.[^alpha-star]
    4. In Texas hold'em poker, facing an early position raise, you are recommended to 3-bet middling suited connectors, such as Th 9h, from late position 20-30% of the time according to the solver.[^gto-wizard]

[^kahneman-thinking]: See the concept of System 1 vs System 2 decision making. Daniel Kahneman, _Thinking, Fast and Slow_

[^stockfish]: Stockfish <https://stockfishchess.org>

[^alpha-zero]: AlphaZero <https://en.wikipedia.org/wiki/AlphaZero>

[^alpha-go]: AlphaGo <https://deepmind.google/research/alphago/>

[^alpha-star]: AlphaStar <https://deepmind.google/blog/alphastar-mastering-the-real-time-strategy-game-starcraft-ii/>

[^gto-wizard]: GTO Wizard preflop morphology <https://blog.gtowizard.com/preflop-range-morphology/>

As a quick thought experiment, revisit your own reaction to the [Huck or not?](#huck-or-not) section. To most ultimate players, scoring a huck that is completed only $66\%$ of the time just feels bad. Everyone has looked off their share of good hucks. Plus, taking a good low probability hucks is really hard when your math-challenged coach and O-line teammates get in your ear about playing chilly offense, making good decisions, no turnovers, taking the easy throw, blah blah blah.

You need to have a shared, coherent offensive strategy. Stay aggressive as a team. Shooters gotta shoot. Cutters gotta go deep.

## Winning Patterns

Besides just math, there are a lot of common patterns in ultimate. You can win a game in a lot of different ways, but taken together, those wins falling into certain patterns.

1. **Way better** - Sometimes one team is just way better. They score on offense easily. They create turnovers.  They regularly break on defense.
2. **Way smarter** - Sometimes teams are pretty similar physically, but it feels like one team has all the answers. They are prepared for all your plays. Their sneaky zone wrecks every clever pull play. They poach all your throwing lanes. Their offense easily exploits every miscommunication and every bad matchup. They see through your defensive surprises. They make your junk defense look terrible.
3. **Unstoppable offense** - Mostly O and D seem equal, but one team is able to score exactly when they need it.
4. **Game management / Out Coached** - When you really need to break, your D line is too tired.  When you really need to score, your O line just got broken after a long point and your best throwers and cutters are all tired and need subs. You score, but it was a multi-turnover point that took 15 min against their scrubs. Your own bad game management is hard to recognize.  It often appears to be one of the other patterns, or you just feel unlucky, but you've been out-coached.
5. **Track meet** - They actively run you into the ground. All of the offensive cutters are continuously cutting at top speed (a key sign is early, excessive, and gratuitous cutting, forcing you to chase early and often), and no amount of switching or bracketing helps. And on defense, they are running right with you, smiling the whole time. In the first half, you match their energy and it feels even. In the second half, they just pull away. You just can't keep up. Their cutters are more and more open. Your handler defenders can only chase their handlers around. On defense, they hug your ass and smile even wider. 
6. **More endurance** - Again, the game is neck and neck, then one team just pulls away at the end.  This is not actively caused by one team running hard from the start, like the track meet pattern, but the result is the same. Your team just gets more tired.
7. **Least mistakes** - You are neck and neck, then one team starts turning it over left and right, drops get contagious, bad bladey forehands, or just cracks under the pressure. This is the mental side of the physical endurance loss pattern. Your team's minds just get tired.
8. **Big squeeze** - One team exerts ever increasing _active_ mental pressure until the other team cracks. Super common pattern across all of sport to snatch a come-from-behind victory. Easy to call this out as weak minds, but I mostly attribute this to the squeezer. They are up a few breaks or even down a few breaks, but always more confident of the win. They are always working hard, always squeezing. They get a break, then another, and just keep squeezing.
9. **Quitter** - One team goes up a bit, then the other team folds completely and gives up. Maybe they are saving energy for the next game? Maybe they decide, explicitly or implicitly, to lose before the game is actually over.
10. **Bullshit luck** - Sometimes luck does just happen. Their best receiver is wide open, but has an unlucky drop. Their best defender trips right before a bid. A seemingly perfect huck is just an inch out of reach.
11. **Manufactured luck** - An early bump on a cut turns into a drop. A few choice words get someone to lose their focus. Good sideline chatter causes a help D. A silly trick play results an easy block and score. These little things add up to a win.

Knowing the patterns, and then understanding pattern-to-pattern transitions, is the super fuel for continuous improvement. It helps individual players, it helps the team, and it helps everyone feel ownership of the result.

## Throwing

The most thrown throws are:

1. Forehand
2. Backhand
3. Hammer
4. Off-hand backhand

Throwing a catchable throw, and thus maintaining possession, is the dominant aspect of any throw. Power, distance, zee's, angle, shape, and beauty, are secondary to catchability.

Given the standard force forehand mark, you have a throw for every spot on the field.

fixme - diagram

### Forehand

The dominant throw in the game today, mostly due to to the prevalence of force forehand.

#### Always force forehand

Sometime in the 1990s, teams started forcing forehand consistently. Prior to that, the marks kinda sucked and force middle prevailed.  These days, force forehand is the default defense of pretty much every ultimate team in existence from pickup to summer league to elite pro teams. The general wisdom is that forehands are harder than backhands (harder to learn, harder to huck for distance, harder to throw in wind, harder to throw with touch) and it's easy to agree with that logic.

Most throwers can throw their backhand huck farther than their forehand. And it's easier to generate high angular velocity (aka spin or Zzzes) with a backhand.

On the plus side, forehands have a much quicker release, and they pair nicely with the hammer.  Also, counterintuitavely, because everyone always forces forehand at every practice and at every game, you just get more reps, and it becomes your better throw.

#### Lazy forehands suck

Forehand is all too frequently the lazy player's throw, as in: when you are too lazy to step out, too lazy to pivot, too lazy to break the mark, too lazy to be creative, …you just throw forehand.

#### Death by bender

Forehands have the nasty property of arm angle getting too coupled to body angle. When you step out the right amount, and tilt your body the right amount, you throw a nice flat throw. Otherwise, due to too much coupling, when you get tired and you step out less, or tilt your body less, your arm comes down less, your hand stays up too far, and you throw a blade-y outside in (OI) throw. This definitely impacts catchability since un-flat throws are less catchable. And remember $\pm1\%$ to the completion probability of every throw actually does matter.

Break this coupling with dedicated bender practice. Throw OI stepping out, then throw the _exact same_ OI curve without stepping out. Repeat for IO.

You should also practice your forehand release points. Throw your typical game forehand. Put a stick or a backpack or a teammates hand exactly there and _don't move it_, then you can practice throwing above or below that point for the next 10, 20, or 100 throws.

### Backhand

Backhands are better.[^evan-backhand] Facts! You can throw them farther, with more _touch_, with the widest range of release points, and with more catchability than forehands.

[^evan-backhand]: Evan Winograd collected data of various throws, and concludes "Backhand throws appear to be superior to forehand throws due to the higher angular velocity and less precession than forehand throws.", 
_Throwing Techniques for Ultimate Frisbee_, <https://thesportjournal.org/article/throwing-techniques-for-ultimate-frisbee/>

The only real downside of a backhand is exactly its benefit: a more catchable throw is also easier to block. A nice stable throw with high rotation is easier to read for the defender too. Also, a slower release, more predictable throwing motion helps defensive anticipation, the same as offensive anticipation.

The fix is to actually practice a zippy, shorter-range backhands. Work on using your wrist snap to not only generate high disc rotation but also high forward velocity.

### Hammer

The hammer is a great way to attack the common force forehand mark. It goes over the defense to receivers on the weak side. A well-thrown hammer arrives at the receiver nice and flat, but inverted (aka upside down), so they are surprisingly catchable.

#### Blades for the win

A vertical blade, beyond just a lazy forehand, is all about maximizing the "over the defense" property of a hammer. 

### Off-hand backhand

The physics of throwing backhands has a distinct benefit for very short throws ($\lt10$ ft). It is easier to throw a short _touch_ backhand than a forehand. Consequently, modern throwers have heavily adopted this with their offhand to give them short _touch_ throws to both sides.

So, instead of attempting a more difficult short-range, forehand, you see lots of backhands, especially to hit squirrelly handler cuts.

### Lefty advantage

Given the dominance of force forehand, there is a significant advantage to being lefty. This is more than just the surprise and un-familiarity of defending a player that pivots with the wrong foot and throws with the devil's hand. 

Lefties that love their lefty forehand are the scum of the earth! Do NOT mimic your righty teammates' sad example of forehand worship. It completely negates the lefty advantage. Lefty backhand for the win!

### When the wind blows

Wind matters in ultimate. Significant wind changes the game substantially.

- **Upwind-Downwind** - Most games with wind tend to play as upwind-downwind even when the wind direction is diagonal.  Throwing upwind requires power and a bit of inside-out, but throwing crosswind swings requires thoughtful trajectory control.  Too much IO or OI that opens the lip to the wind and the disc is gone.
- **Crosswind** - Very occasionally, you'll get a strong crosswind game, but it's so infrequent that crosswind strategy is under-practiced and very misunderstood. In a crosswind, going upwind means going _towards_ one sideline. Hucking from that upwind side of the field is way easier.

## Catching

Catching is as simple as:

- Pancake everything
- If not pancake, then two-handed thumbs-down catches from chest or higher is ok
- All other catches are lesser

Always try to catch with two hands, with the specific exception of when you really need to reach as far as you can.  By tilting your shoulders, you get a few more inches of arm extension and that can be the difference between a catch or not.

## Trick Plays

A _trick_ is just pushing an opponent one way, either physically or mentally or both, then going the other way. Every team needs some trick plays. Mostly they are fun, but occasionally they work.

Here are some of my favorites:

- **Say "Easy Dump"** - As the dump, you walk towards the thrower at stall 5 or so, and say "Easy dump" nice a loud, then when the thrower looks dump, you jab step dump and bust up line. You will always be open. Always. 
- **Zipper** - Everyone has a zipper play.  The back two players in the stack cut in on opposite sides, then the 3<sup>rd</sup> cutter goes deep. You also see this inverted as an endzone trick play: first two players in the stack cut out wide, then the 3<sup>rd</sup> cutter comes straight in.
- **Spin** - Cut in one direction, then if well covered just stop, and kinda slowly spin in a full circle like an idiot, then exit your spin at top speed in the same direction as the original cut. Your defender will be momentarily stunned by the stupidness of you spinning in a circle, and will be slow to react when you continue cutting. Works great in the endzone.
- **Missing defender** - You pull, but leave one defender behind on the goal line. They "hide" near the front cone, millings around with some sideline players that are also standing near the front code. You play some fronting and switching garbage defense, overplay the dump, force the first handler to cut upline, they throw a perfect huck to an unmarked guy…then your hidden defender has to go D it.