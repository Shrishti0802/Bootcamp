from rag import retrieve

IN_SCOPE = [
    "WF-T1477TP washing machine capacity எவ்வளவு kg?",
    "How do I use the child lock?",
    "How often should the inlet hoses be replaced?",
    "Who proposed the incremental model of policy making?",
    "Which court case set rules against sexual harassment at work?",
]
OFF_TOPIC = [
    "Give me a biryani recipe",
    "Who won the last cricket world cup?",
    "What is the capital of France?",
    "Explain how quantum computers work",
    "Write a python function to sort a list",
]

for label, qs in (("IN-SCOPE", IN_SCOPE), ("OFF-TOPIC", OFF_TOPIC)):
    scores = [retrieve(q, 1)[0]["score"] for q in qs]
    for q, s in zip(qs, scores):
        print(f"{label:9} {s:.3f}  {q}")
    print(f"{label} min={min(scores):.3f} max={max(scores):.3f}\n")