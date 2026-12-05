# Sarvam API Chat Test

This standalone Streamlit app tests Sarvam's DeepSeek V4.1 Flash endpoint. It does not change the investigator's CommandCode configuration or its USD cost ledger.

From the project root, run:

```powershell
python -m streamlit run ".\API_LLM Test\chatbot.py"
```

Add a newly generated Sarvam key to the project root `.env`:

```dotenv
SARVAM_API_KEY=your_private_api_key
SARVAM_MAX_COST_INR=50
SARVAM_BUDGET_DB=results/sarvam-test-budget.sqlite
```

The app uses the case-sensitive model ID `deepseekv4.1-flash-1017` and caps each response at 2,000 tokens. The local test budget is ₹50 and persists separately from the investigator's $5 ledger. The estimator uses Sarvam's published rates of ₹14 per million input tokens and ₹55 per million output tokens; update those constants in `chatbot.py` if Sarvam changes its prices.

Keep the API key only in `.env`; do not paste it into chat or share screenshots that expose it. Restart the app after changing `.env`. The app does not contact Sarvam on startup; send a chat message to make a real, billable request. A 401/403 indicates a missing or invalid key, 402 indicates exhausted credits, and 404 indicates an invalid model ID.

References: [Sarvam Chat Completions V2](https://docs.sarvam.ai/api-reference/chat/chat-completions-v2.md) and [Sarvam pricing](https://docs.sarvam.ai/api/getting-started/pricing.md).
