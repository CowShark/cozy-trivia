"""Short reactions shown after each answer.

Reactions are dealt from a shuffled deck, so none repeats until the whole list
has been used.
"""

import random

RIGHT = [
    # plain
    "Right.", "Correct.", "Got it.", "Spot on.", "That's it!", "Nicely done.",
    "Yes.", "Yep.", "Yes indeed.", "Exactly.", "Exactly right.", "Quite right.",
    "That's right.", "That's the one.", "That's correct.", "Right you are.",
    "Correct again.", "Right on.", "Bang on.", "Dead on.", "On the nose.",
    "Precisely.", "Absolutely.", "Indeed.", "Just so.", "Bingo.", "Nailed it.",
    "You got it.", "You've got it.", "Got it.", "Right answer.", 
    "Correct answer.", "Well answered.", "Good answer.",
    "Good call.", "Good pick.", "Good choice.", "Fine choice.", "Smart pick.",
    "Well picked.", "Well chosen.", "Well done.", "Nice one.", "Nice.",
    "Very nice.", "Good.", "Very good.", "Good job.", "Great job.", "Great.",
    "Excellent.", "Splendid.", "Lovely.", "Lovely work.", "Marvellous.",
    "Wonderful.", "Superb.", "Terrific.", "Brilliant.", "Fantastic.", "Ace.",
    "Top marks.", "Full marks.", "A+.", "Gold star.", "Ten points.",
    "Check.", "Confirmed.", "Verified.", "Affirmative.",
    "That'll do it.", "That did it.", "There it is.", "There you go.",
    "Just right.", "Right again.", "Correct once more.", "Another one.",
    "Yes, that's it.", "Yes, exactly.", "Yes, right.", "Mm-hm, correct.",
    # warm
    "Well remembered.", "Good memory.", "Sharp memory.", "You knew it.",
    "You knew that one.", "Knew it, didn't you?", "Of course you knew.",
    "Easy for you.", "Too easy?", "Made that look easy.", "Smooth.",
    "Calm and correct.", "Cool and collected.", "Neatly done.", 
    "Tidy.", "Clean answer.", "Crisp.", "Sharp.",
    "Sharp thinking.", "Clear thinking.", "Good thinking.", "Well reasoned.",
    "Well done.", "Sound reasoning.", "Sensible.", "Shrewd.",
    "Clever.", "Very clever.", "Clever you.", "Smart.", "Well spotted.",
    "Good eye.", "Keen eye.", "Good instinct.", "Trust your gut.",
    "Gut feeling paid off.", "Instinct wins.", "Good hunch.", "Hunch confirmed.",
    "Your guess was right.", "Lucky or clever?", "Clever, not lucky.",
    "No doubt about it.", "Without a doubt.", "No question.", "Certainly.",
    "Definitely.", "For sure.", "Sure enough.", "So it is.", "And so it is.",
    "Right as rain.", "Right on the money.", "Right on target.", "Bullseye.",
    "Hole in one.", "Straight in.", "Clean hit.", "Direct hit.", "On target.",
    "In the bag.", "Sorted.", "Done and dusted.", "Point to you.",
    "One more for you.", "Another for the collection.", "Add it to the pile.",
    "Keep it up.", "On a roll.", "Rolling along.",
    "In the groove.", "Steady as you go.", "Nice and steady.", "Going well.",
    "Doing well.", "You're good at this.", "You're on form.", "In fine form.",
    "Well played.", "Nicely played.", "Good stuff.", "Great stuff.",
    "Lovely stuff.", "Nice work.", "Good work.", "Fine work.", "Solid.",
    "Rock solid.", "Reliable as ever.", "Steady hand.", "As expected.",
    "Never in doubt.", "No doubt.",
    "Happy days.", "How nice.", "How lovely.", "Pleasant.", "Satisfying.",
    "That feels good.", "Feels good, doesn't it?", "A win.", 
    "A little victory.", "Treat yourself.", "Have a biscuit.",
    "Cookie earned.", "That's the stuff.", "Just the ticket.", "Just what it was.",
    "Spot on, as usual.", "Right, as usual.", "Like clockwork.",
    "Like a pro.", "Like an expert.", "Expert answer.", "Scholarly.",
    "Learned.", "Well read.", "Well informed.", "Worldly.",
    "Walking encyclopedia.", "Trivia whiz.", "Quiz whiz.",
    "Brainy.", "Big brain.", "Mind like a library.", "Fact found.",
    "Fact confirmed.", "Filed correctly.", "Memory served.", "Memory serves.",
    "Recall: excellent.", "Correctly recalled.",
    "Yes, yes, yes.", "Oh, nicely.", "Ooh, nice.", "Ah, good.", "Ah, yes.",
    "Aha, correct.", "Huzzah.", "Hooray.", "Yay.", "Woo.", "Hurrah.",
    "Bravo.", "Encore.", "Applause.", "Take a bow.", "Chef's kiss.",
    "Beautifully done.", "Elegantly done.", "Gracefully done.",
    "Effortless.", "Simple as that.", "No trouble at all.", "Piece of cake.",
    "Easy peasy.", "A breeze.", "Plain sailing.", "Like a hot knife through butter.",
    "Just like that.", "Snap.", "Click.", "That clicked.", "It fits.",
    "All lines up.", "Everything checks out.", "Checks out.", "Adds up.",
    "Makes sense.", "Indeed it is.", "Truly.", "Very true.", "True.",
    "Right, and right again.", "A fine answer.", "A good one.", "One for you.",
    #Unhinged
    "Help, I'm trapped in a trivia factory.", "Excelsior!", "Well, well, well!"
]

WRONG = [
    # plain
    "Wrong.", "Now you know!", "A new fact for you.",
    "Nope.", "No.", "Not this time.", "Not that one.", "Not it.",
    "Not right.", "Incorrect.", "Not correct.", "Missed.", "Missed it.",
    "A miss.", "Not so.", "Afraid not.", "Sadly not.", "Alas, no.",
    "Unfortunately not.",
    "Off the mark.", "Wide of the mark.",
    "Not the one.", "Other one.", "Wrong one.", "Different answer.",
    "Not the answer.", "Not the right one.", "That's not it.", "Not that.",
    "Hmm, no.", "Ah, no.", "Oops.",
    "Whoops.", "Oh well.", "Ah well.", "Never mind.", "No matter.",
    "No harm done.", "No worries.", "Not to worry.", 
    "Fair guess.", "Good guess.", "Reasonable guess.",
    "Sensible guess.", "Worth a try.", "Good try.", "Nice try.", "Fair try.",
    "Brave try.", "Bold guess.", "Bold choice.", "Interesting choice.",
    "Plausible, though.", "I see why.", "Understandable.", "Easy to mix up.",
    "A tricky one.", "Tricky.", "That was tricky.", "Sneaky question.",
    "A tough one.", "Tough one.", "Hard one.", "That was a hard one.",
    "Not an easy one.", "A puzzler.", "A head-scratcher.",
    "Stumped this time.", "Caught out.",
    "That one got away.", "Slipped away.", "Slipped through.", "Next time.",
    "Maybe next time.", "Moving on.", "Shake it off.", "Brush it off.", "Let it go.",
    "Don't fret.", "Don't sweat it.", "All good.", "Still good.",
    "That's alright.", "That's okay.", "Totally fine.", "Quite alright.",
    # gentle and curious
    "Now you know.", "Now we know.", "Learned something.", "Something new.",
    "Something new today.", "A fresh fact.", "One for the memory.",
    "Tuck that away.", "File that one.", "Good to know.", "Worth knowing.",
    "Handy to know.", "Interesting, isn't it?", "Who knew?", "Fancy that.",
    "Well, how about that.", "There's a thing.", "Huh, interesting.",
    "Surprising, right?", "Bet you'll remember that.", "You'll remember now.",
    "It'll stick now.", "That'll stick.", "Remember that one.",
    "Noted for next time.", "A lesson learned.", "Fact acquired.", "One more fact for you.",
    "Here's a fact for you.", "Today's discovery.",
    "A little discovery.", "Curious, isn't it?", "Fun fact unlocked.",
    "New fact unlocked.", "Breathe.", "No big deal.", "Small thing.",
    "Little blip.", "Tiny wobble.", "Just a wobble.", "A small stumble.",
    "Minor detour.", "Not today.", "Not this round.", "Another day.",
    "You'll get the next.", "Next one, maybe.",
    "Onwards and upwards.", "Carry on.",
    "Press on.", "Steady on.", "Easy to miss.",
    "Even experts miss that.", "Lots of people miss that.", "A common slip.",
    "Common mixed up.", "A classic mix-up.", "Classic trap.",
    "The question was sneaky.", "Blame the question.", "Unfair question, honestly.",
    "Unfair question, really.",
]


class ReactionDeck:
    """Deals reactions in shuffled order without repeating until all are used."""

    def __init__(self, reactions: list[str]):
        self._all = list(reactions)
        self._deck: list[str] = []
        self._last: str | None = None

    def draw(self) -> str:
        if not self._deck:
            self._deck = self._all[:]
            random.shuffle(self._deck)
            # avoid the same reaction twice in a row across a reshuffle
            if len(self._deck) > 1 and self._deck[-1] == self._last:
                self._deck[0], self._deck[-1] = self._deck[-1], self._deck[0]
        self._last = self._deck.pop()
        return self._last


right_deck = ReactionDeck(RIGHT)
wrong_deck = ReactionDeck(WRONG)
