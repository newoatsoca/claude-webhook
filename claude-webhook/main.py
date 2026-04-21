from flask import Flask, request, jsonify
import anthropic
import os

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

def load_prompt(niche):
    niche_map = {
        "service": "service.txt",
        "restaurant": "restaurant.txt",
        "ecommerce": "ecommerce.txt"
    }
    filename = niche_map.get(niche.lower(), "ecommerce.txt")
    with open(f"prompts/{filename}", "r") as f:
        return f.read()

@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    
    lead = data.get("lead", {})
    few_shot_examples = data.get("few_shot_examples", "None yet.")
    email_type = data.get("type", "cold")  # cold or followup
    original_message = data.get("original_message", "")

    if email_type == "followup":
        prompt = f"""
Write a short follow-up email (under 80 words) to {lead.get('first_name', 'there')}.
This is follow-up #{lead.get('followup_count', 1)}.
Reference that you emailed them recently without being pushy.
Be casual and human. One sentence CTA.

Original email sent:
{original_message}
"""
    else:
        template = load_prompt(lead.get("niche", "ecommerce"))
        prompt = template.format(
            business_name=lead.get("business_name", ""),
            first_name=lead.get("first_name", "there"),
            city=lead.get("city", ""),
            instagram_url=lead.get("instagram_url", "N/A"),
            few_shot_examples=few_shot_examples
        )

    # Generate email body
    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}]
    )
    email_body = message.content[0].text

    # Generate subject line
    subject_prompt = f"""
Write one cold email subject line for this email. 
Under 8 words. No clickbait. Sounds human and specific.
Niche: {lead.get('niche')}
Business: {lead.get('business_name')}

Email:
{email_body}

Reply with the subject line only.
"""
    subject_message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=50,
        messages=[{"role": "user", "content": subject_prompt}]
    )
    subject_line = subject_message.content[0].text.strip()

    return jsonify({
        "email_body": email_body,
        "subject_line": subject_line
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)