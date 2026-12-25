"""Shows the best policy section for some real questions, and for some the policies do not cover.
Used once to choose MIN_SCORE in app/rag.py. It needs no database.

    docker compose run --rm tests python -m scripts.check_search
"""

import numpy as np

from app import rag

COVERED = {      # question -> the section that answers it
    "How many days can I carry over to next year?": "Carrying leave over to the next year",
    "do i need a doctors note": "Sick leave",
    "my wife is having a baby, how long can I be off?": "Parental leave",
    "How much notice for a two week holiday?": "Annual leave",
    "can I work from Portugal for a month": "Working from another country",
    "Which days must I be in the office?": "Working from home",
    "Do I get paid for extra hours?": "Overtime",
    "what's the hotel budget in Mumbai": "Business travel",
    "Can I claim my wifi bill?": "Home internet",
    "Will the company pay for an online course?": "Learning budget",
    "Can I add my parents to the insurance?": "Health insurance",
    "My manager is harassing me, who do I tell?": "Harassment and unfair treatment",
    "can I freelance on weekends": "Second jobs",
    "How long do I have to stay after resigning?": "Notice period",
    "bonus for recommending someone for a job": "Referring a friend",
    "someone took my laptop": "Lost or stolen devices",
    "I clicked on a phishing link": "Suspicious emails",
    "How long should my password be?": "Passwords and sign-in",
    "vpn won't connect": "VPN",
    "When will I get a new laptop?": "Laptops",
    "I need a second screen at home": "Monitors and accessories",
    "Can I install Photoshop?": "Installing software",
    "When is the helpdesk open?": "IT support hours",
}
NOT_COVERED = ["Does the company pay for a gym membership?", "What is the dress code?", "Can I bring my dog to the office?",
               "Is there free parking?", "How do I get a home loan?", "What is the CEO's favourite film?",
               "What is the best recipe for biryani?"]


def main():
    chunks = [c for file in sorted(rag.FOLDER.glob("*.md")) for c in rag.split(file.read_text(encoding="utf-8"))]
    vectors = np.array(list(rag.embedder().embed([f"{d}: {s}\n{b}" for d, s, b in chunks])))
    first = in_top = 0
    for question in [*COVERED, *NOT_COVERED]:
        scores = vectors @ next(iter(rag.embedder().query_embed(question)))
        order = np.argsort(-scores)[:rag.TOP]
        names, want = [chunks[i][1] for i in order], COVERED.get(question)
        first += names[0] == want
        in_top += want in names
        place = f"found at {names.index(want) + 1}" if want in names else "MISSED" if want else "not covered"
        right = f"{scores[order[names.index(want)]]:.2f}" if want in names else "    "
        print(f"{place:12} right {right}  best {scores[order[0]]:.2f}  {question}  ->  {names[0]}")
    print(f"\n{len(chunks)} sections. Right one first: {first} of {len(COVERED)}. In the top {rag.TOP}: {in_top} of {len(COVERED)}.")


if __name__ == "__main__":
    main()
