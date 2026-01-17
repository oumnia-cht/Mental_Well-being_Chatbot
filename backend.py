from flask import Flask, request, jsonify
from flask_cors import CORS
import os, random, re
from openai import OpenAI

app = Flask(__name__)
CORS(app)

# Essaye de charger l'API, mais continue sans si échec
try:
    client = OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url="https://api.deepseek.com/v1"
    )
    DEEPSEEK_AVAILABLE = True
    print("✅ DeepSeek API chargée")
except:
    DEEPSEEK_AVAILABLE = False
    print("⚠️ DeepSeek non disponible, mode local activé")

# =====================
# RÉPONSES LOCALES RICHES
# =====================
RESPONSES = {
    "fr": {
        "greeting": [
            "Bonjour 💙 Comment vas-tu aujourd'hui ?",
            "Salut ! Je suis là pour toi. Comment te sens-tu ? 💙",
            "Hello ! Merci de me parler. Comment ça va ? 🌟"
        ],
        "anxiety": [
            "L'anxiété peut être vraiment épuisante 💙 As-tu remarqué ce qui la déclenche ? Parfois, identifier les déclencheurs aide à mieux gérer.",
            "Je comprends que l'anxiété peut tout submerger 🫂 Prends une respiration lente : inspire 4 secondes, retiens 4, expire 6. Répète 3 fois.",
            "Ces périodes d'anxiété sont difficiles 🌟 Essaie de te concentrer sur tes sens : que vois-tu ? qu'entends-tu ? ça peut ancrer dans le présent."
        ],
        "sadness": [
            "La tristesse a besoin d'être accueillie, pas combattue 💙 Permets-toi de la ressentir sans jugement.",
            "Parfois, écrire ce qu'on ressent peut libérer un poids 🌿 Pas besoin que ce soit parfait, juste sincère.",
            "La tristesse passe comme les nuages 🏔️ Elle ne définit pas qui tu es. Je suis là avec toi 💙"
        ],
        "anger": [
            "La colère est une émotion valide 🧠 Elle montre que quelque chose est important pour toi.",
            "Prends un moment pour toi 🚶‍♀️ Une marche rapide peut aider à canaliser cette énergie.",
            "Essaie de mettre des mots sur ce qui te met en colère 📝 Parfois, l'exprimer atténue l'intensité."
        ],
        "advice_request": [
            "💡 Pour t'aider mieux, peux-tu me dire un peu plus sur ta situation ?",
            "🌟 Chaque personne est différente. Pour des conseils adaptés, dis-moi ce qui se passe précisément.",
            "🫂 Je veux te donner le meilleur conseil possible. Peux-tu développer un peu ?"
        ],
        "just_talk": [
            "Je t'écoute avec toute mon attention 💙 Parle-moi de ce qui te préoccupe.",
            "Vas-y, je suis là pour entendre ce que tu as sur le cœur 🌟",
            "Dis-moi tout, sans filtre 🫂 Parfois, verbaliser aide à y voir plus clair."
        ],
        "technical_issue": [
            "Mon cœur est là pour toi, même si la technologie bugge un peu 💙 Parlons de ce qui ne va pas.",
            "Je suis présente, vraiment 🌟 Dis-moi ce qui te tracasse.",
            "Ton bien-être compte plus que la technique 🫂 Je t'écoute."
        ]
    },
    "en": {
        "greeting": [
            "Hello 💙 How are you today?",
            "Hi! I'm here for you. How are you feeling? 💙",
            "Hello! Thanks for talking to me. How's it going? 🌟"
        ],
        "anxiety": [
            "Anxiety can be really exhausting 💙 Have you noticed what triggers it? Sometimes identifying triggers helps manage better.",
            "I understand anxiety can be overwhelming 🫂 Take a slow breath: inhale 4 seconds, hold 4, exhale 6. Repeat 3 times.",
            "These anxious periods are tough 🌟 Try focusing on your senses: what do you see? hear? it can ground you in the present."
        ],
        "sadness": [
            "Sadness needs to be welcomed, not fought 💙 Allow yourself to feel it without judgment.",
            "Sometimes writing down what we feel can release a weight 🌿 It doesn't need to be perfect, just sincere.",
            "Sadness passes like clouds 🏔️ It doesn't define who you are. I'm here with you 💙"
        ],
        "just_talk": [
            "I'm listening with all my attention 💙 Tell me what's worrying you.",
            "Go ahead, I'm here to hear what's on your heart 🌟",
            "Tell me everything, unfiltered 🫂 Sometimes verbalizing helps see things more clearly."
        ]
    }
}


def detect_language(text):
    text_lower = text.lower()
    french_words = ["je", "suis", "bonjour", "triste", "anxiété", "conseil", "parler"]
    english_words = ["i", "am", "hello", "sad", "anxiety", "advice", "talk"]

    fr_score = sum(1 for w in french_words if w in text_lower)
    en_score = sum(1 for w in english_words if w in text_lower)

    return "fr" if fr_score >= en_score else "en"


def detect_intent(text):
    text_lower = text.lower()

    # Détection d'émotions
    if any(word in text_lower for word in ["anxiété", "anxieux", "anxious", "stress", "stressé", "panique"]):
        return "anxiety"
    elif any(word in text_lower for word in ["triste", "sad", "déprimé", "déprime", "down", "malheureux"]):
        return "sadness"
    elif any(word in text_lower for word in ["colère", "énervé", "angry", "fâché", "rage", "furieux"]):
        return "anger"
    elif any(word in text_lower for word in ["conseil", "aide", "que faire", "advice", "help", "what to do"]):
        return "advice_request"
    elif any(word in text_lower for word in ["parler", "talk", "discuter", "juste parler", "just talk", "écoute"]):
        return "just_talk"
    elif any(word in text_lower for word in ["bonjour", "hello", "hi", "salut", "coucou"]):
        return "greeting"

    return "general"


@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        message = data.get("message", "").strip()

        if not message:
            lang = "fr"
            return jsonify({
                "response": random.choice(RESPONSES[lang]["greeting"]),
                "emotion": "neutral",
                "language": lang
            })

        lang = detect_language(message)
        intent = detect_intent(message)

        # Essayer DeepSeek si disponible
        if DEEPSEEK_AVAILABLE and len(message) > 10:
            try:
                system_prompt = """
                Tu es un assistant psychologique empathique. Réponds en 2-4 phrases.
                Sois chaleureux, utilise des emojis, offre un espace d'écoute.
                Langue: français si l'utilisateur parle français, sinon anglais.
                """

                completion = client.chat.completions.create(
                    model="deepseek-chat",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message}
                    ],
                    temperature=0.7,
                    max_tokens=300
                )

                response_text = completion.choices[0].message.content

                return jsonify({
                    "response": response_text,
                    "emotion": intent,
                    "language": lang,
                    "source": "deepseek"
                })

            except Exception as e:
                print(f"⚠️ Fallback to local: {e}")
                DEEPSEEK_AVAILABLE = False

        # Mode local - réponses riches
        if intent in RESPONSES.get(lang, {}):
            response = random.choice(RESPONSES[lang][intent])
        else:
            # Réponse générale adaptée
            if lang == "fr":
                responses = [
                    "Je te comprends 💙 C'est important de parler de ce qui te préoccupe.",
                    "Merci de me partager ça 🌟 Je suis là pour t'écouter.",
                    "Ton ressenti est important 🫂 Dis-moi en plus si tu le souhaites."
                ]
            else:
                responses = [
                    "I understand you 💙 It's important to talk about what worries you.",
                    "Thank you for sharing that 🌟 I'm here to listen.",
                    "Your feelings matter 🫂 Tell me more if you wish."
                ]
            response = random.choice(responses)

        return jsonify({
            "response": response,
            "emotion": intent,
            "language": lang,
            "source": "local"
        })

    except Exception as e:
        print(f"❌ Error: {e}")
        lang = detect_language(message) if 'message' in locals() else "fr"

        return jsonify({
            "response": random.choice(
                RESPONSES[lang]["technical_issue"]) if lang in RESPONSES else "Je suis là pour toi 💙",
            "emotion": "neutral",
            "language": lang,
            "source": "error_fallback"
        })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "deepseek_available": DEEPSEEK_AVAILABLE,
        "mode": "hybrid"
    })


if __name__ == "__main__":
    print("🧠 Chatbot Psychologique - Mode Hybride")
    print("✅ Prêt à recevoir des messages")
    app.run(debug=True, port=5000)