# ArthSetu (अर्थसेतु)

A financial-safety assistant for people who are new to formal banking. It checks messages for scams, explains loan documents, matches users to government welfare schemes and scores their financial resilience. The interface offers 9 languages, including English.

- **Live demo:** [http://13.206.235.248](http://13.206.235.248), on one AWS EC2 server in Mumbai
- **Health check:** [http://13.206.235.248/health](http://13.206.235.248/health)
- **Tests:** 290, run by GitHub Actions on Python 3.10 and 3.11

> This is a prototype. There are no accounts: each browser gets a private ID in a cookie. Don't enter real Aadhaar, PAN or bank details. UPI payments and RBI Sachet reports are simulated.

## How a message is handled

```
Message from the web app
        |
  Input guardrails          mask 7 kinds of PII (Aadhaar, PAN, UPI PIN, OTP/CVV, IFSC, card,
                            account), block 8 prompt-injection patterns
        |
  Extractor and Sutradhar   update the user profile, detect language, pick 1 of 16 intents
        |
  Prahari (always runs)     score the message for fraud, then apply the payment rule
  Bodhak / Shilpi / Vivek   run when the intent needs them
        |
  Sutradhar                 writes the reply from the agents' results
        |
  Output guardrails         remove guaranteed-return claims, mask PII again, add disclaimers
```

| Agent | What it does |
|---|---|
| **Sutradhar** | Detects language, intent and tone, routes the message and writes the reply |
| **Prahari** | Scores fraud risk with weighted regular expressions and an LLM, and takes the higher score |
| **Bodhak** | Explains loan letters and other financial documents |
| **Shilpi** | Matches the user's profile to welfare schemes with fixed eligibility rules |
| **Vivek** | Calculates the Arth Score (0 to 100) and suggests next steps |

LLM calls go only to Amazon Bedrock, when `BEDROCK_MODEL_ID` is set. If it doesn't answer, the agents use local rules and `core/replies.py` writes a short reply in one of 9 languages. `call_llm` masks PII again in everything it sends. On EC2, Bedrock access comes from the server's IAM role, so no AWS keys are stored.

## Policy rules

Whether a payment should be blocked isn't left to the LLM. Five rules are written as Python conditions in `core/cedar_engine.py`, and every decision is saved to an SQLite audit table.

`policies/guardrails.cedar` describes the same rules in Cedar syntax as a specification. The app doesn't read that file or use the AWS Cedar engine.

```cedar
// Rule 1: Block UPI transfers immediately when a scam threat is critical
forbid (principal, action == Action::"InitiateUPILitePayment", resource)
when { context.threat_level == "CRITICAL" };

// Rule 2: Block high-interest debt when user is in severe financial distress
forbid (principal is User, action == Action::"ApplyForLoan", resource)
when { principal.arth_score < 30 && context.debt_ratio > 60 };

// Rule 3: Restrict KYC/Aadhaar document sharing to verified institutions
forbid (principal, action == Action::"ShareKYCDocument", resource)
unless { context.requestor_type == "verified_bank" || context.requestor_type == "government_portal" };

// Rule 4: Government welfare claims are always explicitly permitted
permit (principal, action == Action::"ClaimGovernmentScheme", resource);

// Rule 5: Block high-value transfers (>Rs 5,000) for vulnerable users under threat
forbid (principal is User, action == Action::"ApproveHighValueTransfer", resource is Transfer)
when { principal.arth_score < 40 && resource.amount_inr > 5000 && context.threat_level != "SAFE" };
```

In the chat flow, Prahari evaluates Rule 1 (payments) on every message. The other four rules are implemented and tested, but no agent calls them yet.

## What runs where

| Part | Status |
|---|---|
| Starlette API, Next.js app, Nginx | Running on EC2 |
| Profiles, conversations, policy audit log | SQLite on the server |
| Session memory | Redis if configured, otherwise local |
| Scam-report pipeline: SQS, 2 Lambda functions, 2 DynamoDB tables | Written as an AWS SAM template (`template.yaml`), **not deployed** |
| OpenSearch scheme search | Client and seed script written, **not used by the chat flow** |

When `SQS_QUEUE_URL` is empty, scam reports aren't queued and the app carries on without them. When the DynamoDB table can't be reached, the check for earlier reports returns no match.

### Planned scam-report pipeline

```
Scam report -> SQS -> FraudParserFunction -> DynamoDB: ScamReports, ScamNetwork
                                                 ^
                       ScamAggregatorFunction (every hour)
```

## Response evaluation

`core/ai_evaluator.py` scores an answer on financial safety, PII containment, agreement with the policy decision, actionability, tone and accuracy. It uses local rules and, if a key is set, an LLM. It runs only on `/api/v1/chat/validate` and `/api/v1/eval/validate`, not on every chat reply.

## Tests

```bash
python run_tests.py
```

| Area | Tests |
|---|---|
| AI response scenarios, validation and edge cases | 60 |
| Vernacular fraud detection and flows | 42 |
| Policy rules | 36 |
| Welfare scheme eligibility | 30 |
| Scam engine | 13 |
| AWS tools (mocked) | 11 |
| End-to-end user journeys | 10 |
| Guardrails | 9 |
| Agent orchestration | 9 |
| Visitor privacy | 14 |
| Masking before the LLM | 12 |
| Bedrock client | 7 |
| Replies without an LLM, in 9 languages | 22 |
| API endpoints | 8 |
| Frontend contracts | 7 |
| **Total** | **290** |

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Service status |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/chat` | Send a message and get the full reply |
| `POST` | `/api/v1/chat/stream` | The same, streamed as server-sent events |
| `POST` | `/api/v1/chat/validate` | Reply plus an evaluation report |
| `POST` | `/api/v1/eval/validate` | Evaluate any question and answer |
| `GET`, `POST` | `/api/v1/profile/me` | Read or update your profile |
| `GET` | `/api/v1/session/me` | Your latest session state |
| `GET` | `/api/v1/history/me` | Your conversation history |
| `GET` | `/api/v1/scam-network/stats` | Scam report statistics |
| `GET` | `/api/v1/cedar/audit` | Your policy decisions |
| `GET` | `/api/v1/cedar/stats` | Policy decision totals |
| `GET` | `/api/v1/system/status` | System status |

The server identifies a visitor by the `arthsetu_visitor` cookie and ignores any user ID in a request. Asking for another visitor's data returns 403.

```bash
curl -c cookies.txt -b cookies.txt -X POST http://13.206.235.248/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "I got a KYC OTP link. Is it safe?", "language": "en"}'
```

## Repository layout

```
agents/      Sutradhar, Prahari, Bodhak, Shilpi, Vivek and the profile extractor
core/        agent graph, guardrails, policy rules, evaluator, LLM client, memory
channels/    WhatsApp (Twilio) and Telegram adapters, not connected to a route
tools/       scam patterns, scheme matcher, OCR, speech, AWS clients
policies/    policy specification in Cedar syntax
lambda/      SQS fraud parser and hourly aggregator
frontend/    Next.js app
scripts/     EC2 setup, SAM deploy, OpenSearch seeding
tests/       290 tests in 20 modules
main.py      Starlette app and routes
```

## Deployment

`scripts/ec2_userdata.sh` sets up the server: Nginx on port 80, the API on 8000 and the Next.js app on 3000.

The SAM stack is deployed by hand, from the `workflow_dispatch` trigger in GitHub Actions or with `scripts/deploy_aws.sh`. It needs AWS credentials.

Browsers allow microphone input only over HTTPS, so voice input doesn't work on the plain HTTP demo address.

## Helplines shown in the app

Integrated into the user guide and fraud shield interfaces:
- **1930**: National Cybercrime Reporting Portal ([cybercrime.gov.in](https://cybercrime.gov.in))
- **1915**: National Consumer Helpline ([consumerhelpline.gov.in](https://consumerhelpline.gov.in))
- **1800-180-1551**: Kisan Call Centre (Agriculture & KCC Advisory)
- **1800-11-1979**: PM SVANidhi National Support Helpline

## Getting Started Locally

### Prerequisites

- Python 3.10 or 3.11
- Node.js 20.9 or newer and npm
- Optional: AWS CLI and AWS SAM CLI (for cloud provisioning)

### Backend Setup

1. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install production dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your keys (BEDROCK_MODEL_ID is optional)
   ```

4. Start the backend server:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   npm install
   ```

2. Start the development server:
   ```bash
   npm run dev
   ```

   Open `http://localhost:3000` in your browser.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
