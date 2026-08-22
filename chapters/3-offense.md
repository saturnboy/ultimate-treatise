# Offense

## Efficiency is king?

If you start on offense, and never turn it over, you're guaranteed to win.  Thus, turnover-free maximum efficient offense is king.  FALSE!  Yes, it's true that zero turnover offense guarantees a win (assuming you win the flip), but this brand of reductive thinking has resulted in overly conservative play in ultimate at every level from peewee to summer league to club nationals to the pros.

## Goals are all you need

Winning requires scoring goals. The mathematically correct offensive strategy is exactly that, at every decision point simply choose the option that maximizes goals. That's it. Not much of a cosmic insight to be fair.  But most importantly, realize that all other events like completing passes, turnovers, hucks, and blocks, must necessarily be secondary, only goals matter. 

One familiar example of a maximize goals strategy, that counterintuitively increases turnovers, is the classic "punt and zone" strategy frequently used in super high wind games. The offense is intentionally and immediately hucking it downwind with a minimal (or zero) chance of success. The offense is choosing to turn the disc over on a huck, play defense, force a turnover, and re-take possession with much improved field position.  If that sequence of events leads to more goals being scored than their regular offense, then it is the _correct_ offensive strategy, efficiency be damned.

## Fancy Math

Real life never fits the model, that's why sports are so entertaining, and that's why we play the games. BUT, with some simple mathematical modeling, we can illuminate the wondrous complexity of offensive strategy, and the associated defensive counters.

We'll use math to ask and answer questions like:

- Huck it or work it? -> Huck more (usually)
- Can efficiency win? -> The relative efficiency gap is what matters
- When is a timely break? -> Break to win (duh!), but also to take half
- Is calling "same" really better?  -> Yes!

But fancy math...fixme

### Huck or not?

Let's start with a simple example...

You can advance the disc 10 yards with throws that are completed 95% of the time (only 1 in 20 is a turnover), and it takes 8 throws to score. Or you can huck it 80 yd with a single throw to score 66.6% of the time (2 out of 3 are goals, and 1 is a turnover). Should you huck it?

8 throws to score needs .95^8 = 0.663, so 66.3%. Or 1 huck to score 66.6% of the time.  You huck it!

Think of this as game theory optimal (GTO) ultimate. Before we get deeper into even more math there are a couple of things to note. 

1. Humans are consistently shown to be overly conservative in games. After hundreds of years of chess, and chess theory, the last ~10 years of AI chess solvers strongly favor attacking and aggressive play. The same has happened in Go, an even more ancient and complex game.  Same in the StarCraft 2 video game bot developed by Google DeepMind. In Texas hold'em poker, even facing an early position raise, you are recommended to 3-bet middling suited connectors such as 10h 9h according to the solver. Again and again, the math recommends very aggressive play.
2. Humans are systematically, even evolutionarily bad at making snap decisions that involve probability, even when they should know better. 
3. Lastly, just marinate a bit on your initial reaction to the above example. To most of us, scoring a huck only 66% just feels bad. Even 75% (3 out of 4) might not feel all that great, especially when your coach and O-line captain get in your ear about chilly offense, making good decisions, etc.

Let's take an even more extreme example, when does it make sense to huck it even if the odds of scoring are just 10%? Again, we can make a plot of the number of throws vs the per-throw success rate to see the decision line.

.8^10 = 0.107 10.7%

But optimal play is more complicated, because every turnover by the offense is an opportunity for them to get a D and potentially a short field.

#### Real data on hucking

..fix me


### The flip

> "Good ol' rock. Nothing beats that!"
>
> --- Bart Simpson

The most common way to decide who receives the pull to start the game is to simultaneously flip a pair of discs and call "same" or "different". It's easy to suspect that flipping a frisbee might not be entirely fair[^flip-skyd][^flip-reddit], since it is not nearly as symmetrical as a coin. Thankfully, some quick probability algebra reveals the correct strategy _even_ in the face of an unfairly flipping frisbee.

[^flip-skyd]: <https://skydmagazine.com/2011/02/heads-tails/>

[^flip-reddit]: <https://www.reddit.com/r/ultimate/comments/slrs1/frisbee_flipping_statisticsprobability/>

Given a bias of $\varepsilon$, arbitrarily applied to heads, the probability of heads is increased and tails is decreased.

$$
\begin{aligned}
P_H &= 0.5 + \varepsilon \\
P_T &= 0.5 - \varepsilon
\end{aligned}
$$

The probability of the flip landing _same_ is:

$$
\begin{aligned}
P_{HH} &= P_H \times P_H = (0.5 + \varepsilon)^2 = 0.25 + \varepsilon + \varepsilon^2 \\
P_{TT} &= P_T \times P_T = (0.5 - \varepsilon)^2 = 0.25 - \varepsilon + \varepsilon^2 \\
P_{\text{same}} &= P_{HH} + P_{TT} = 0.5 + 2 \varepsilon^2
\end{aligned}
$$

The probability of the flip landing _different_ is:

$$
\begin{aligned}
P_{HT} &= P_H \times P_T = (0.5 + \varepsilon) * (0.5 - \varepsilon) = 0.25 - \varepsilon^2 \\
P_{TH} &= P_T \times P_H = (0.5 - \varepsilon) * (0.5 + \varepsilon) = 0.25 - \varepsilon^2 \\
P_{\text{diff}} &= P_{HT} + P_{TH} = 0.5 - 2 \varepsilon^2
\end{aligned}
$$

Clearly, $P_{\text{same}} = 0.5 + 2 \varepsilon^2 > 50\%$, so always call _same_, but don't expect a noticeable bump since the benefit is a meager $2 \varepsilon^2$. Even a huge bias of 10% (so 60% heads / 40% tails) is only 52% same vs 48% different.

| Always call "same" |
|:---:|
| ![](images/p_same_vs_bias.svg) |
| Calling "same" is always in your favor. When the bias is low (near zero), the advantage is quite small. |

#### Fairing the flip

If you demand the flipping object be fair, you should probably just use a coin. If you must use a frisbee, you can guarantee a fair flip using Von Neumann's fairing algorithm[^fairing-algo].

[^fairing-algo]: <https://en.wikipedia.org/wiki/Fair_coin#Fair_results_from_a_biased_coin>

1. Flip twice (importantly, separately track the _first_ flip and _second_ flip)
2. If you get HH or TT, then ignore it and try again
3. If you get HT (heads first, then tails second), then call it "heads". If you get TH, then call it "tails"

Even with bias, $P_{HT} = P_{TH}$ is guaranteed. Deciding the pull is as simple as calling "heads" or "tails", then flipping pairs until you get a valid outcome. Notably, while fairness is assured, a quick result is not. You might flip and discard a few times.

## Winning Patterns

1. Way better - sometimes one team is just way better.  They score on offense easily. And they generate turnovers and score on defense.
2. Way smarter - sometimes teams are pretty similar, but it feels like one team has all the answers. They are prepared for all your plays. Their sneaky zone wrecks every pull play.  They poach all your throwing lanes.  Their offense easily exploits every miscommunication and every bad matchup.  They make your junk defense look terrible.
3. Unstoppable Offense - Defense seems equal, but one team is able to score exactly when they need it.
4. Game management / Out Coached - you need a break, but your D line is too tired.  You need a score, but the O line just got broken after a long point and your best throwers and cutters are all tired and need subs. You score, but it was a multi-turnover point that took 15 min against their scrubs.  This one can be hard to recognize, and it often appears as one of the other patterns. 
5. Track meet - They actively run you into the ground. All of the offensive cutters are continuously cutting at top speed (a key sign is early, excessive, and gratuitous cutting, forcing you to chase early and often), and no amount of switching or bracketing helps. And on defense, they are running right with you, smiling the whole time. In the first half, you match their energy and it feels even. In the second half, they just pull away. You just can't keep up. Their cutters are more and more  open. Your handler defenders can only chase their handlers around. On defense, they hug your ass and smile even wider. 
6. Endurance - Again, the game is neck and neck, then one team just pulls away at the end.  This is not actively caused by one team running hard from the start, like the track meet pattern, but the result is the same. Your team just gets more tired.
7. Least mistakes - neck and neck, then one team starts turning it over left and right, drops get contagious, bad bladey forehands, or makes all the mistakes, or cracks under pressure. This is the mental side of the endurance loss pattern. Your team's minds just get tired.
8. Big squeeze - one team exerts ever increasing active mental pressure until the other team cracks. Super common pattern across all of sport to snatch a come-from-behind victory. Easy to call this out as complacency, but you need to have a "no quit" mindset.
9. Quitter - one team goes up a bit, then the other team folds completely and gives up. Maybe they are saving energy for the next game? Maybe they decide, explicitly or implicitly, to lose before the game is actually over.
10. Bullshit Luck - sometimes luck happens. Their best receiver is wide open, but has an unlucky drop. Their best defender trips right before a bid.  A seemingly perfect huck is just an inch out of reach.
11. Manufactured Luck - a bump on a cut turns into a drop, a few choice words get someone to lose their focus, good sideline chatter causes a help D, a silly trick play causes an easy block and score. These little things add up to a win.

Knowing the patterns, and then understanding pattern-to-pattern transitions, is the super fuel for continuous improvement. It helps individual players, it helps the team, and it helps everyone feel ownership of the result.

## Throwing

### Forehands

..fixme

#### Forehand love
Sometime in the 1990s, teams started forcing forehand consistently. Prior to that, the marks kinda sucked and force middle prevailed.  These days, force forehand is the default defense of pretty much every ultimate team in existence from B Summer League teams to elite pro teams. The general wisdom is that forehands are harder than backhands (harder to learn, harder to huck for distance, harder to throw in wind, etc) and it's easy to see the logic.

Forehand hucks are hard, and it's particularly hard to generate high disc rpms. Typically, most throwers have a bigger backhand than forehand. Lazy forehand throwers tend to put too much blade (outside in, aka anhyzer, aka mung) on their throws making them more difficult to catch. Lazy forehand throwers don't like to pivot much, so when forcing forehand it's less likely the thrower has a step-around low backhand break.  

#### Forehands suck
..fixme

#### Death by blade
..fixme

#### Blades for the win
..fixme

#### Lefty advantage
Given the dominance of force forehand, there is a significant advantage to being lefty.  This is more than just the surprise of defending a player that pivots with the wrong foot and throws with the wrong hand. 

Lefties that love their lefty forehand are the scum of the earth! Do NOT mimic your righty teammates' sad example of forehand devotion. It completely negates the lefty advantage. Lefty backhand for the win!

### When the wind blows

Wind matters in ultimate. Significant wind changes the game substantially. Most games with wind tend to play as upwind-downwind even when the wind direction is diagonal. Very occasionally, you'll get a strong crosswind game, but it's so infrequent that crosswind strategy is often misunderstood.

## Catching

Catching is as simple as:

- Pancake everything
- If not pancake, two-handed thumbs-down from chest height up is ok
- All other catches are lesser
- Always try to catch with two hands, with the specific exception of when you really need to reach as far as you can.  By tilting your shoulders, you get a few more inches of extension and that can be the difference between a catch or not.

## Trick Plays

A _trick_ is just pushing an opponent one way, either physically or mentally, then going the other way.

Here are some of my favorites:

- Say "Easy Dump"
- D-Spy on the pull
- Zipper