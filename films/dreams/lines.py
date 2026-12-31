L=["You dream for about two hours, every single night.",
"So why is it all gone by breakfast?",
"Some people think they just don't dream.",
"But your brain may be throwing them away.",
"When you're awake, a chemical called noradrenaline helps your brain save memories.",
"But in dream sleep, the cells that make it go almost silent.",
"So the dream plays, but nobody hits record!",
"And in mice, scientists found cells that switch on in dream sleep, and help erase memories.",
"That might be a good thing.",
"Imagine waking up, sure that your giant goldfish was real!",
"So if you want to keep a dream, write it down the second you wake up.",
"Because in a few minutes, it's gone."]
A=["[excited] You DREAM for about TWO HOURS, every SINGLE night!",
"[curious] So why is it ALL GONE by BREAKFAST?",
"[laughing] Some people think they just DON'T dream!",
"[surprised] But your BRAIN may be THROWING them AWAY!",
"[excited] When you're AWAKE, a chemical called NORADRENALINE helps your brain SAVE memories!",
"[surprised] But in DREAM sleep, the cells that MAKE it go almost SILENT!",
"[excited] So the dream PLAYS, but NOBODY hits RECORD!",
"[amazed] And in MICE, scientists found cells that SWITCH ON in dream sleep, and help ERASE memories!",
"[curious] That might be a GOOD thing!",
"[laughing] Imagine waking up, SURE that your GIANT GOLDFISH was REAL!",
"[excited] So if you want to KEEP a dream, WRITE it down the SECOND you wake up!",
"[surprised] Because in a few MINUTES, it's GONE!"]
import json
if __name__=="__main__":
    open("audio/script.txt","w").write(" ".join(L)); open("audio/script_acted.txt","w").write(" ".join(A)); json.dump(L,open("script.json","w"))
