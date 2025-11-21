#!/usr/bin/env python3
import os, time, requests

RASA_URL = os.environ.get("RASA_URL", "http://localhost:5005")

msgs = {
  1:  "How many people live in vitoria?",
  2:  "Could you name some beaches in Vitória?",
  3:  "Besides urban life, what else does Vitória boast?",
  4:  "What encircles the city?",
  5:  "What factors make it especially appealing?",
  6:  "Where exactly is the Espírito Santo city located?",
  7:  "In which state is Vitória?",
  8:  "Which city is the capital of Espírito Santo?",
  9:  "Which cities make up the metropolitan region?",
 10:  "What are Vitória's geographic borders?",
 11:  "Which area borders Vitória to the south?",
 12:  "Which area borders Vitória to the north?",
 13:  "Which area borders Vitória to the east?",
 14:  "Which area borders Vitória to the west?",
 15:  "What is Vitória's summer weather like?",
 16:  "What is Vitória's winter weather like?",
 17:  "Which month sees the most rainfall in Vitória?",
 18:  "When should I visit to minimize rain?",
 19:  "What kind of activity is especially important there?",
 20:  "What are the main products of local craftsmanship?",
 21:  "When does the panel makers’ festival take place?",
 22:  "What are the main features of the festival?",
 23:  "Where can visitors go during the festival?",
 24:  "Who is affiliated with the paneleiras association?",
 25:  "Where do the artisans work?",
 26:  "What facilities does the warehouse include?",
 27:  "Where do the makers source their clay?",
 28:  "Where is the Mulembá Valley?",
 29:  "From where is Rhizophora mangle extracted?",
 30:  "What is another name for Rhizophora mangle?",
 31:  "How do they remove tannin from the bark?",
 32:  "Where is the waterproof tannin dye destined for?",
 33:  "Which traditional dishes are served in the still-hot pots?",
 34:  "Where are moqueca and torta capixaba typically served?",
 35:  "What service robots do?",
 36:  "Could you give an example of a popular service robot?",
 37:  "Which is the most popular domestic service robot?",
 38:  "In what ways do service robots assist people?",
 39:  "What was the first industrial robot called?",
 40:  "What tasks do service robots perform?",
 41:  "Who are the users that service robots assist?",
 42:  "Who exactly is Joseph F. Engelberger?",
 43:  "Which people can service robots assist?",
 44:  "How do service robots work?",
 45:  "Who is referred to as the “father of the robot arm”?",
 46:  "What are service robots?",
 47:  "What criteria must a robotic arm satisfy?",
 48:  "Which organization defined the term “service robots”?",
 49:  "Which rules must robotic arms follow?",
 50:  "Could you give a standard definition of service robots?",
 51:  "What is the degree of autonomy in robotics?",
 52:  "How can degrees of autonomy be classified?",
 53:  "What did the IFR propose?",
 54:  "What is the IFR?",
 55:  "How can service robots be categorized?",
}

stories = [
  [12, 3, 40], [5, 14, 2], [33, 34, 20], [9, 10, 11], [7, 8, 6],
  [15, 18, 16], [21, 22, 23], [24, 25, 26], [27, 28, 29], [30, 31, 32],
  [4, 1, 13], [19, 33, 34], [35, 38, 41], [39, 42, 45], [46, 47, 49],
  [48, 53, 54], [52, 51, 55], [37, 36, 40], [43, 44, 52], [50, 46, 54],
  [17, 18, 15], [3, 5, 4], [6, 7, 8], [9, 12, 14], [10, 11, 13],
  [16, 17, 18], [19, 20, 21], [22, 23, 24], [25, 26, 27], [28, 29, 30],
  [31, 32, 33], [34, 1, 2], [35, 39, 50], [37, 41, 43], [38, 44, 52],
  [45, 47, 49], [46, 48, 55], [36, 40, 42], [53, 54, 51], [52, 35, 45],
]

def parse_intent(text: str):
    r = requests.post(f"{RASA_URL}/model/parse", json={"text": text}, timeout=10)
    r.raise_for_status()
    data = r.json()
    intent = data.get("intent", {})
    return intent.get("name"), intent.get("confidence", 0.0)

def send_msg(sender: str, text: str):
    r = requests.post(f"{RASA_URL}/webhooks/rest/webhook",
                      json={"sender": sender, "message": text}, timeout=15)
    r.raise_for_status()
    return r.json()

def main():
    total, ok = 0, 0
    for i, seq in enumerate(stories, start=1):
        sender = f"story-{i:02d}-{int(time.time())}"
        print(f"\n=== Story {i:02d} (sender={sender}) ===")
        for qn in seq:
            total += 1
            user_msg = msgs[qn]
            expected_intent = f"question {qn}"
            got_intent, conf = parse_intent(user_msg)
            mark = "✓" if got_intent == expected_intent else "✗"
            if mark == "✓":
                ok += 1
            print(f"\nUser: {user_msg}")
            print(f"Intent: expected={expected_intent} | got={got_intent} ({conf:.3f}) {mark}")
            replies = send_msg(sender, user_msg)
            if not replies:
                print("Bot: [no response]")
            else:
                for m in replies:
                    text = m.get("text") or m.get("image") or str(m)
                    print(f"Bot: {text}")
        time.sleep(0.05)
    print(f"\nDone. Intent matches: {ok}/{total} ({ok/total*100:.1f}%).")

if __name__ == "__main__":
    main()
