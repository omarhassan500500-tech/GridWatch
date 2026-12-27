import os
from flask import Blueprint, render_template, request, abort
from app.models import Bill, Tariff
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

ai_bp = Blueprint("ai", __name__)

SYSTEM_PROMPT = """
You are the GridWatch energy assistant.
Explain electricity bills in simple English.
Use the supplied bill information for exact figures.
Give practical energy-saving recommendations.
Never invent prices or payment information.
Only answer electricity and billing questions.
Use plain text without Markdown or asterisks.
Keep answers short and clear.
Do not repeat greetings.
Use numbered points for recommendations.
Never claim a bill was sent unless confirmed.
If an issued bill is past its due date, explain that it is overdue.
Do not recommend unsafe water heater temperatures.
"""

@ai_bp.route("/ai-assistant", methods=["GET", "POST"])
def assistant():

    # Local Docker browser access. Keep internal loopback access for local tests.
    if request.remote_addr not in ("127.0.0.1", "::1"):
        import hashlib
        import hmac
        from flask import Response

        from os import getenv
        digest = getenv("GRIDWATCH_AI_DIGEST", "")
        host = request.host.lower()
        if not digest or host not in ("localhost:5050", "127.0.0.1:5050"):
            abort(403)
        if request.method == "POST" and request.headers.get("Origin") != "http://" + host:
            abort(403)
        auth = request.authorization
        if not (auth and auth.type == "basic" and auth.username == "gridwatch"
                and hmac.compare_digest(
                    hashlib.sha256((auth.password or "").encode()).hexdigest(), digest)):
            return Response("AI login required", status=401, headers={
                "WWW-Authenticate": 'Basic realm="GridWatch AI"',
                "Cache-Control": "no-store",
            })

    bills = Bill.query.order_by(Bill.bill_id.desc()).all()
    answer = None
    error = None
    question = ""
    bill_id = None

    if request.method == "POST":

        bill_id = request.form.get("bill_id", type=int)
        question = request.form.get("question", "").strip()
        bill = Bill.query.get(bill_id) if bill_id else None

        if not bill:
            error = "Please select a valid bill."

        elif not question or len(question) > 1000:
            error = "Enter a valid question."

        elif not os.getenv("GEMINI_API_KEY"):
            error = "Gemini API key is not configured."

        else:
            tariff = Tariff.query.get(bill.tariff_id)

            context = f"""
            Consumption: {bill.total_kwh} kWh
            Total amount: GBP {bill.total_amount}
            Status: {bill.status}
            Tariff: {tariff.plan_name if tariff else 'Unknown'}
            Billing start: {bill.period_start}
            Billing end: {bill.period_end}
            Due date: {bill.due_on}
            Current date: {__import__("datetime").date.today()}
            """

            try:
                client = genai.Client(
                    api_key=os.getenv("GEMINI_API_KEY")
                )

                response = client.models.generate_content(
                    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                    contents=context + "\nQuestion: " + question,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        max_output_tokens=1500
                    )
                )

                answer = response.text

                if not answer:
                    error = "No AI response received."

            except Exception as exc:
                print("Gemini error:", type(exc).__name__)
                error = "Gemini request failed. Check API key, model availability and quota."

    return render_template(
        "ai_assistant.html",
        bills=bills,
        answer=answer,
        error=error,
        question=question,
        bill_id=bill_id
    )


