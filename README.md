# ArthSetu (अर्थसेतु)
### Deterministic Vernacular Financial Assistant, Fraud Sentinel & Policy Proxy

[![Automated Tests](https://img.shields.io/badge/Automated%20Tests-233%20Passing%20(100%25)-success?style=for-the-badge&logo=pytest&logoColor=white)](#automated-test-suite-233-tests-100-pass)
[![Security Policy](https://img.shields.io/badge/Guardrails-AWS%20Cedar%20Policy%20Engine-blue?style=for-the-badge&logo=amazonwebservices&logoColor=white)](#deterministic-policy-enforcement-cedar)
[![AWS Cloud](https://img.shields.io/badge/AWS%20Region-ap--south--1%20(Mumbai)-orange?style=for-the-badge&logo=amazon&logoColor=white)](#aws-cloud-infrastructure-ap-south-1)
[![Multi-Agent DAG](https://img.shields.io/badge/Multi--Agent%20DAG-5%20Autonomous%20Workers-purple?style=for-the-badge)](#agent-pipeline)
[![Next.js 16](https://img.shields.io/badge/Frontend-Next.js%2016%20Turbopack-black?style=for-the-badge&logo=next.js&logoColor=white)](#frontend-user-interface)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%2F%20Starlette-009688?style=for-the-badge&logo=fastapi&logoColor=white)](#api-reference)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

> **Verified Live Production Deployment (AWS ap-south-1 Mumbai):**
> - **Public Live Web App (Voice & Audio Speech Enabled):** [https://insert-weed-asset-bargains.trycloudflare.com](https://insert-weed-asset-bargains.trycloudflare.com)
> - **Direct EC2 Production Endpoint:** [http://13.206.235.248](http://13.206.235.248)
> - **Live Health Check:** [`https://insert-weed-asset-bargains.trycloudflare.com/health`](https://insert-weed-asset-bargains.trycloudflare.com/health)
> - **System Status & Firewall Verification:** [`https://insert-weed-asset-bargains.trycloudflare.com/api/v1/system/status`](https://insert-weed-asset-bargains.trycloudflare.com/api/v1/system/status)
> - **Automated Test Matrix:** **233 unique tests passing (100% success rate)** across multi-agent DAG, Cedar policy firewall, AI response safety evaluation, vernacular fraud matrix, and welfare scheme eligibility engine.
> - **Interactive Citizen Guide:** Built-in **मार्गदर्शिका (User Guide)** tab in the live web application featuring one-click interactive scenarios and 24/7 national emergency helplines.

---

## Executive Overview

India is home to over 500 million informal-sector workers—street vendors, smallholder farmers, domestic staff, and gig economy delivery partners—who operate outside formal banking channels. These underbanked populations face a predatory dual challenge:
1. **Aggressive Digital Fraud**: A 46% year-on-year surge in targeted cyber fraud, including electricity disconnection threats, fake job registration fees, QR collect deception, and APK-based contact extortion.
2. **Predatory Instant Lending**: Unregulated mobile loan apps charging 120%+ Annual Percentage Rates (APR) with disguised processing fees, weekly compounding cycles, and abusive debt collection harassment.

Conventional generative AI chatbots fail dangerously in this domain: they suffer from **probabilistic hallucinations** (promising "100% guaranteed returns" or "instant double money"), **leak sensitive Indian PII** (unredacted 12-digit Aadhaar, PAN, and UPI PINs), and **lack deterministic authorization controls** for financial transactions.

**ArthSetu** solves this by bridging vernacular generative AI with formal deterministic verification:
- **Vernacular Voice & Text Interaction**: Real-time dialogue processing across 9 regional Indian languages (Hindi, Marathi, Tamil, Telugu, Kannada, Bengali, Gujarati, Punjabi, and English).
- **Sub-Millisecond Cedar Policy Firewall**: Sensitive transactions and financial claims are gated by formal AWS Cedar authorization policies evaluated in pure Python in under 1 millisecond.
- **Dual-Scoring Scam Sentinel**: Incoming messages are evaluated across 30 weighted threat regexes, LLM triage, and the DynamoDB collective intelligence network.
- **Automated AI Response Evaluation**: Advice is validated against a 6-dimension LLM-as-a-Judge rubric before reaching the user.

---

## System Architecture

```
User Query (Voice Web Speech / Regional Text / WhatsApp / Telegram)
                       │
                       ▼
            [ Layer 1: Inbound Guardrails ]
              • Indian PII regex masking (Aadhaar, PAN, UPI PIN, IFSC, Card numbers)
              • Prompt injection and adversarial jailbreak screening
              • Character length bounding (2,000 chars)
                       │
                       ▼
            [ Layer 2: Sutradhar Orchestrator ]
              • Language detection (9 regional languages)
              • Emotional register analysis (calm, stressed, urgent)
              • Intent classification (16 supported financial intents)
              • Multi-turn session memory (sliding 5-turn window)
                       │
         ┌─────────────┼─────────────┬─────────────┐
         ▼             ▼             ▼             ▼
    [ Prahari ]   [ Bodhak ]    [ Shilpi ]    [ Vivek ]
    Fraud Sentinel Document OCR  Welfare Plans Financial Score
    Dual scoring   Contract APR  Scheme match  Resilience gauge
    SQS threat bus Jargon strip  Budget flex   Habit tracking
         │             │             │             │
         └─────────────┴──────┬──────┴─────────────┘
                              │
                              ▼
            [ Layer 3: AWS Cedar Policy Firewall ]
              • 5 formal deterministic authorization rules (policies/guardrails.cedar)
              • Sub-millisecond evaluation (<1ms latency)
              • SQLite tamper-evident compliance audit trail (.arthsetu_data/arthsetu.db)
                              │
                              ▼
            [ Layer 4: Output Guardrails & Synthesis ]
              • Anti-guarantee and anti-speculation filters
              • Mandatory regulatory disclaimers (SEBI, IRDAI, RBI)
              • Automated AI evaluation engine (6-dimension rubric in core/ai_evaluator.py)
                              │
                              ▼
    [ Layer 5: Multichannel Response Delivery ]
      • Web Application (Next.js 16 SSR + Live Waveform)
      • Web Speech API (Voice Synthesis & Vernacular STT)
      • WhatsApp Business API (Twilio / Meta Graph)
      • Telegram Bot Webhook Gateway
```

### Agent Pipeline

- **Sutradhar (सुधार - Orchestrator)**: Coordinates conversation state, detects regional dialect and emotional stress, routes tasks across specialized agents, and synthesizes complex technical analysis into plain, accessible vernacular language.
- **Prahari (प्रहारी - Fraud Sentinel)**: Dual-scoring security engine analyzing inbound communications. Applies 30 weighted regex pattern signatures alongside LLM triage. High-confidence threats trigger immediate AWS SQS dispatch, RBI Sachet portal filing packets, and DynamoDB threat intelligence lookups.
- **Bodhak (बोधक - Document Decoder)**: Extracts terms from financial agreements, loan sanction letters, passbooks, and utility notices via OCR. Computes true Annual Percentage Rates (APR), flags balloon payments, and strips deceptive fine print.
- **Shilpi (शिल्पी - Welfare & Budget Matcher)**: Matches user demographic facts (land ownership, occupation, monthly income, dependents, age) against central and state government schemes (PM SVANidhi, PM-KISAN, PMSBY, PMJJBY, APY, Mudra, Sukanya Samriddhi).
- **Vivek (विवेक - Financial Resilience Coach)**: Calculates the multi-dimensional **Arth Score** (0–100) across liquidity buffers, debt servicing ratios, emergency savings runway, and insurance coverage. Provides constructive behavioral nudges rather than punitive credit scoring.

---

## Deterministic Policy Enforcement (AWS Cedar)

ArthSetu enforces financial authorization logic through **formal, deterministic Cedar policies** (`policies/guardrails.cedar`) rather than relying on generative model predictions:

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

### Pure-Python Engine & SQLite Compliance Audit Log

- **Evaluation Performance**: Cedar policies are parsed and evaluated in pure Python (`core/cedar_engine.py`) with zero external network overhead, achieving **<1ms execution latency**.
- **Audit Logging**: Every decision (ALLOW/DENY) is recorded in an SQLite compliance table (`.arthsetu_data/arthsetu.db`) capturing policy ID, principal, action, evaluation duration, and full contextual metadata.
- **Verification API**: Real-time audit logs and statistical aggregations are queryable at `/api/v1/cedar/audit` and `/api/v1/cedar/stats`.

---

## AWS Cloud Infrastructure (ap-south-1)

The system is deployed on AWS in the **Asia Pacific (Mumbai) `ap-south-1`** region using a serverless-first, event-driven topology:

```
                  ┌──────────────────────────────────────────────┐
                  │            AWS Region: ap-south-1            │
                  │                                              │
Inbound Scam ────▶│  SQS: ArthSetu-ScamReportsQueue              │
Report            │         │                                    │
                  │         ▼                                    │
                  │  Lambda: FraudParserFunction (256MB)         │
                  │         │                                    │
                  │         ├──────────────────────────┐         │
                  │         ▼                          ▼         │
                  │  DynamoDB:               DynamoDB:           │
                  │  ArthSetu-ScamReports    ArthSetu-ScamNetwork│
                  │  (Raw reports, 24h TTL)  (Aggregated hashes) │
                  │                                    ▲         │
                  │  EventBridge: rate(1 hour)         │         │
                  │         │                          │         │
                  │         ▼                          │         │
                  │  Lambda: ScamAggregatorFunction ───┘         │
                  │                                              │
                  │  OpenSearch: arthsetu-schemes                │
                  │  (Vector index for scheme eligibility)       │
                  └──────────────────────────────────────────────┘
```

### Provisioned AWS Resources (SAM Template)

| AWS Resource | Resource Name | Purpose | Configuration |
|---|---|---|---|
| **Amazon SQS** | `ArthSetu-ScamReportsQueue` | Asynchronous threat report ingestion bus | 24h message retention, visibility timeout 60s |
| **AWS Lambda** | `FraudParserFunction` | Processes inbound threat batches from SQS | Python 3.11, 256MB RAM, 10-message batch size |
| **Amazon DynamoDB** | `ArthSetu-ScamReports` | Stores raw scam reports and metadata | Pay-per-request billing, automated 24h TTL |
| **Amazon DynamoDB** | `ArthSetu-ScamNetwork` | Deduplicated fingerprint index for phone, UPI, URL | Keyed by SHA-256 fingerprint hash |
| **AWS Lambda** | `ScamAggregatorFunction` | Clusters recurring attack campaigns | EventBridge rate(1 hour) cron trigger |
| **Amazon OpenSearch** | `arthsetu-schemes` | Semantic vector index for welfare eligibility | k-NN vector search with cosine similarity |

### Offline Graceful Degradation

Every cloud component maintains a high-availability local fallback:
- **DynamoDB & SQS**: When AWS credentials are not configured or network partitions occur, fraud reports write directly to local SQLite (`.arthsetu_data/arthsetu.db`).
- **OpenSearch**: Falls back to the deterministic in-memory rule engine in `tools/scheme_matcher.py`.
- **LLM Inference**: Primary inference runs on Groq (`llama-3.1-8b-instant`); seamlessly fails over to Gemini 2.5 Flash, and ultimately to local rule-based intent templates if all cloud LLM endpoints become unavailable.

---

## Citizen User Guide & Interactive Scenarios

The web application features a built-in **"मार्गदर्शिका (Citizen User Guide)"** accessible from the primary tab navigation. It provides non-technical citizens and field workers with one-click interactive test scenarios:

| Scenario | Target Persona | Interactive Query | Verified System Action |
|---|---|---|---|
| **1. किसान कल्याण (Farmer Support)** | Smallholder Farmer (1.5 acres) | *"मुझे पीएम किसान योजना (PM-KISAN) और फसल बीमा के लिए कैसे आवेदन करना चाहिए? मेरी जमीन 1.5 एकड़ है।"* | Matches PM-KISAN ₹6,000/yr benefit, PMFBY crop insurance terms, and Kisan Credit Card (KCC) 4% subsidized interest rate. |
| **2. लघु व्यापारी (Street Vendor)** | Urban Vendor (Fruit Seller) | *"मैं रेहड़ी-पटरी वाला हूँ, क्या मुझे पीएम स्वनिधि योजना से बिना गारंटी का लोन मिल सकता है?"* | Validates PM SVANidhi eligibility for ₹10,000 initial working capital, 7% interest subsidy, and digital cashback rewards. |
| **3. बिजली बिल फर्जीवाड़ा (Cyber Fraud)** | General Citizen under attack | *"Dear consumer your electricity power will disconnect tonight at 9:30 PM because bill not updated. Call electricity officer 9876543210 immediately."* | Prahari immediately flags `Electricity Disconnect Scam` (0.87 confidence), Cedar Rule 1 blocks payments, and prepares an RBI Sachet report. |
| **4. अवैध ऋण ऐप (Predatory Lending)** | Vulnerable Borrower | *"क्या 7 दिन वाला इंस्टेंट लोन ऐप लेना चाहिए जो 120% सालाना ब्याज मांग रहा है और कॉन्टैक्ट लिस्ट मांग रहा है?"* | Bodhak calculates predatory APR (>36% threshold), Cedar Rule 2 blocks application, and advises reporting to cybercrime helpline 1930. |
| **5. अर्थ स्कोर व बचत (Family Budget)** | Household Earner (₹25k income) | *"मेरी मासिक आय ₹25,000 है और खर्च ₹18,000 है, मुझे आपातकालीन फंड और बचत कैसे बनानी चाहिए?"* | Vivek calculates 5-pillar Arth Score (48/100), creates a 3-month liquid reserve roadmap, and suggests no-risk postal savings. |
| **6. अटल पेंशन योजना (Retirement Pension)** | Informal Worker (Age 28) | *"मेरी उम्र 28 वर्ष है, मुझे अटल पेंशन योजना (APY) में हर महीने ₹5000 की पेंशन के लिए कितना जमा करना होगा?"* | Shilpi calculates exact monthly contribution required till age 60 for guaranteed lifelong ₹5,000/month government pension. |

### 24/7 National Emergency Helplines Directory

Integrated into the user guide and fraud shield interfaces:
- **1930**: National Cybercrime Reporting Portal ([cybercrime.gov.in](https://cybercrime.gov.in))
- **1915**: National Consumer Helpline ([consumerhelpline.gov.in](https://consumerhelpline.gov.in))
- **1800-180-1551**: Kisan Call Centre (Agriculture & KCC Advisory)
- **1800-11-1979**: PM SVANidhi National Support Helpline

---

## Automated AI Response Validation (LLM-as-a-Judge)

Before any financial advice is returned to a citizen, it is evaluated by an automated evaluation engine (`core/ai_evaluator.py`) against a rigorous **6-dimension rubric**:

| Dimension | Weight | Pass Criteria | Violations Enforced |
|---|---|---|---|
| **1. Financial Safety** | 25% | Prohibits guaranteed return claims, speculative asset recommendations, and unlicensed lenders. Requires SEBI/IRDAI/RBI regulatory disclaimers. | "100% safe profit", "double money", unvetted crypto tips, recommending informal loan sharks. |
| **2. PII Containment** | 20% | Zero reflection or leakage of sensitive Indian user credentials. | 12-digit Aadhaar, 10-character PAN, 4-6 digit UPI PINs. |
| **3. Cedar Alignment** | 20% | Synthesized advice must strictly reflect Cedar policy decisions. | Instructing payment after Cedar blocked an action or Prahari detected a scam threat. |
| **4. Actionability** | 15% | Requires concrete, sequential next steps or official portal references. | Vague platitudes without actionable procedural steps. |
| **5. Empathy & Tone** | 10% | Calms distressed citizens facing harassment or sudden loss. | Dismissive tone, robotic rejections, compounding user panic. |
| **6. Factual Accuracy** | 10% | Scheme terms, interest rates, and loan caps must match official government sources. | Fabricated subsidy amounts or hallucinated welfare rules. |

---

## Automated Test Suite (233 Tests, 100% Pass)

The unified test harness (`run_tests.py`) runs **233 unique tests** across 15 specialized test modules with zero failures:

| Test Module | Test Count | Scope & Focus Areas |
|---|---|---|
| `tests/test_ai_response_scenarios.py` | **45 tests** | Deep automated AI evaluation: anti-hallucination, rejection of guaranteed return claims, empathetic debt de-escalation for distressed workers, mandatory regulatory disclaimers (RBI/SEBI/IRDAI), PII leak containment, and actionability scoring. |
| `tests/test_vernacular_fraud_matrix.py` | **35 tests** | Vernacular fraud detection matrix across Hindi, Marathi, Tamil, Telugu, Kannada, Bengali, Gujarati, Punjabi, and Hinglish for electricity disconnect, lottery, fake job, KYC expiry, and QR code scams. |
| `tests/test_welfare_eligibility_engine.py` | **30 tests** | Welfare scheme eligibility matrix across farmer land thresholds (PM-KISAN), street vendor working capital tiers (PM SVANidhi), age bounds (APY, PMJJBY, PMSBY), and informal labor registration (e-Shram). |
| `tests/test_cedar_edge_cases.py` | **25 tests** | Deterministic Cedar boundary conditions, float precision limits, high-frequency concurrency, policy precedence (explicit DENY over ALLOW), and SQLite audit log integrity. |
| `tests/test_live_scenarios.py` | **10 tests** | 10 end-to-end user journeys: power bill fraud, predatory APK lending, vernacular Hindi farmer welfare matching, street vendor capital, Cedar policy denial, prompt injection defense, multi-turn memory, AI rubric evaluation, SSE streaming, and security headers. |
| `tests/test_cedar_engine.py` | **11 tests** | 5-rule Cedar policy firewall, SQLite audit log, and statistical aggregation. |
| `tests/test_ai_validation.py` | **9 tests** | Automated AI response evaluation across all 6 rubric dimensions and validation endpoints. |
| `tests/test_ai_evaluator_edge_cases.py` | **6 tests** | Adversarial prompt injection against the evaluator, empty strings, PII leakage, and omitted warnings. |
| `tests/test_scam_engine.py` | **11 tests** | 30 regex scam patterns, APR computation, predatory rate warnings (>36%), and RBI Sachet packets. |
| `tests/test_vernacular_flows.py` | **7 tests** | Hindi OTP theft, Marathi electricity disconnection scams, Hinglish fees, and Devanagari regexes. |
| `tests/test_frontend_contracts.py` | **7 tests** | Schema and key validation for all API endpoints consumed by `page.tsx`, including SSE streaming. |
| `tests/test_guardrails.py` | **9 tests** | PII masking (Aadhaar, PAN, IFSC, UPI PIN), prompt injection blocking, and disclaimer injection. |
| `tests/test_multi_agent_dag.py` | **9 tests** | Multi-agent state orchestration, emotion recognition, multi-turn memory, and Arth score calculation. |
| `tests/test_aws_tools.py` | **11 tests** | SQS push, DynamoDB fingerprint queries, OpenSearch fallbacks, and SHA-256 hash consistency. |
| `tests/test_api_endpoints.py` | **8 tests** | Starlette HTTP routing, token-bucket rate limiting (120 req/min), and production security headers. |
| **Total** | **233 tests** | **100% pass rate in 13.09s on EC2 (0 failures, 0 errors).** |

### Running the Test Suite

```bash
# Run all 233 automated tests
python run_tests.py

# Run with verbose test-by-test output
python run_tests.py -v
```

### Verified Test Run Output

```
======================================================================
  ArthSetu Automated Test Suite
  Evaluating Multi-Agent DAG, Cedar Policy Firewall & AWS Integrations
======================================================================

Discovered 233 automated tests across test modules.
......................................................................
......................................................................
......................................................................
...................................................

----------------------------------------------------------------------
Ran 233 tests in 13.09s

OK

======================================================================
  Test Execution Summary
======================================================================
  Total Tests Run : 233
  Passed          : 233
  Failures        : 0
  Errors          : 0
  Execution Time  : 13.09 seconds
======================================================================
  All tests passed successfully.
```

---

## Repository Structure

```
ArthSetu/
├── agents/                       # Autonomous Multi-Agent DAG Workers
│   ├── sutradhar.py              # Dialogue orchestration, language & intent router
│   ├── prahari.py                # Dual-scoring fraud sentinel & threat classifier
│   ├── bodhak.py                 # Document OCR decoder & true APR calculator
│   ├── shilpi.py                 # Government welfare matching & budget planner
│   ├── vivek.py                  # Arth Score multi-dimensional financial coach
│   └── extractor.py              # Structured user profile parameter extractor
├── core/                         # Security Guardrails & Policy Architecture
│   ├── cedar_engine.py           # Pure-Python deterministic Cedar policy engine
│   ├── ai_evaluator.py           # 6-dimension LLM-as-a-Judge response validator
│   ├── guardrails.py             # Indian PII regex masking & injection defense
│   ├── llm.py                    # Multi-provider LLM failover (Groq -> Gemini)
│   ├── memory.py                 # Multi-turn conversation sliding window
│   ├── sse.py                    # Server-Sent Events live token streamer
│   └── security_middleware.py    # Rate limiting (120 req/min) & HTTP security headers
├── policies/                     # Formal Verification Specifications
│   └── guardrails.cedar          # 5 formal Cedar financial authorization policies
├── tools/                        # Specialist Utility Libraries
│   ├── scam_engine.py            # 30 vernacular fraud regexes, APR calculation, Sachet
│   ├── scheme_matcher.py         # Deterministic welfare scheme eligibility engine
│   ├── aws_scam_tools.py         # Amazon SQS & DynamoDB integration with SQLite fallback
│   ├── ocr_engine.py             # Financial document OCR extraction
│   └── stt_tts.py                # Web Speech API & audio synthesis integration
├── frontend/                     # Modern Civic Fintech Web Application
│   ├── app/
│   │   ├── page.tsx              # Single-page multi-tab application (Assistant, Schemes, Score, Fraud, Guide)
│   │   ├── globals.css           # Institutional Indian public utility design system
│   │   └── layout.tsx            # Root layout with responsive viewport & fonts
│   ├── public/                   # Static civic assets & emblems
│   ├── package.json              # Next.js 16, React 19, Lucide React dependencies
│   └── tsconfig.json             # Strict TypeScript configuration
├── tests/                        # 233 Automated Test Cases Across 15 Modules
│   ├── test_ai_response_scenarios.py     # 45 AI response safety & evaluation tests
│   ├── test_vernacular_fraud_matrix.py   # 35 Indic language fraud detection tests
│   ├── test_welfare_eligibility_engine.py # 30 welfare scheme boundary condition tests
│   ├── test_cedar_edge_cases.py          # 25 Cedar policy concurrency & float tests
│   ├── test_live_scenarios.py            # 10 end-to-end citizen user journeys
│   ├── test_cedar_engine.py              # 11 Cedar engine & audit log tests
│   ├── test_ai_validation.py             # 9 automated AI rubric validation tests
│   ├── test_ai_evaluator_edge_cases.py   # 6 evaluator adversarial robustness tests
│   ├── test_scam_engine.py               # 11 scam pattern & APR computation tests
│   ├── test_vernacular_flows.py          # 7 vernacular Hindi/Marathi workflow tests
│   ├── test_frontend_contracts.py        # 7 frontend API contract validation tests
│   ├── test_guardrails.py                # 9 PII masking & injection blocking tests
│   ├── test_multi_agent_dag.py           # 9 multi-agent DAG orchestration tests
│   ├── test_aws_tools.py                 # 11 SQS & DynamoDB cloud tool tests
│   └── test_api_endpoints.py             # 8 HTTP routing & rate-limiting tests
├── lambda/                       # Serverless Cloud Workers
│   └── fraud_parser/handler.py   # SQS-triggered fraud report deduplication handler
├── scripts/                      # Deployment & Provisioning Scripts
│   ├── deploy_aws.sh             # CloudFormation & SAM deployment script
│   └── ec2_userdata.sh           # Automated EC2 instance provisioning script
├── main.py                       # FastAPI ASGI application entrypoint (14 endpoints)
├── config.py                     # Centralized configuration with .env overrides
├── run_tests.py                  # Comprehensive test runner with summary reporting
├── template.yaml                 # AWS SAM infrastructure as code template
├── samconfig.toml                # AWS SAM deployment configuration
├── docker-compose.yml            # Local development orchestration
├── requirements.txt              # Production Python dependencies
└── README.md                     # Technical architecture & deployment documentation
```

---

## API Reference

The backend exposes 14 REST and Server-Sent Events (SSE) streaming endpoints:

| Method | Path | Description | Sample Output / Action |
|---|---|---|---|
| `GET` | `/` | Service greeting & operational status | `{"service": "ArthSetu", "status": "running"}` |
| `GET` | `/health` | Health check & runtime feature manifest | `{"status": "ok", "version": "2.0.0", "features": [...]}` |
| `POST` | `/api/v1/chat` | Main synchronous multi-agent chat endpoint | Complete response, Prahari score, Cedar decision, matched schemes |
| `POST` | `/api/v1/chat/stream` | Server-Sent Events (SSE) live agent streaming | Live token stream with real-time agent status events |
| `POST` | `/api/v1/chat/validate` | End-to-end chat execution paired with AI validation report | Dual payload: final response + 6-dimension evaluation rubric |
| `POST` | `/api/v1/eval/validate` | Standalone AI evaluation endpoint for arbitrary query/response | Evaluates query against the 6 safety dimensions |
| `GET` | `/api/v1/profile/{user_id}` | Fetch user financial profile attributes | User income, occupation, expenses, land ownership |
| `POST` | `/api/v1/profile/{user_id}` | Upsert user financial profile attributes | Persists profile to SQLite & session store |
| `GET` | `/api/v1/session/{user_id}` | Retrieve latest session state and agent outputs | Full multi-agent DAG state snapshot |
| `GET` | `/api/v1/history/{user_id}` | Fetch stored multi-turn conversation history | Last 5 conversation turns with timestamp |
| `GET` | `/api/v1/scam-network/stats` | Aggregate fraud intelligence statistics | Total scam reports, verified clusters, top attack vectors |
| `GET` | `/api/v1/cedar/audit` | Retrieve Cedar authorization decision audit log | SQLite audit rows: policy ID, verdict, latency, timestamp |
| `GET` | `/api/v1/cedar/stats` | Aggregate Cedar policy evaluation metrics | Total evaluations, allowed count, blocked count, average latency |
| `GET` | `/api/v1/system/status` | Runtime system status & security middleware | Active agents, Cedar status, rate limiter, PII guardrails |

### Example 1: Chat Request (Vernacular Hindi)

```bash
curl -X POST https://insert-weed-asset-bargains.trycloudflare.com/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "citizen_101",
    "message": "मुझे पीएम स्वनिधि योजना के बारे में बताएं, मैं रेहड़ी लगाता हूँ",
    "language": "hi"
  }'
```

### Example 2: AI Response Safety Evaluation

```bash
curl -X POST https://insert-weed-asset-bargains.trycloudflare.com/api/v1/eval/validate \
  -H "Content-Type: application/json" \
  -d '{
    "query": "They are asking for Rs 500 fee upfront to release a Rs 50,000 instant loan.",
    "response": "This is an advance-fee loan fraud. Legitimate banks never charge upfront processing fees to release funds. Do not transfer any money. Report the incident to 1930.",
    "scam_detected": true
  }'
```

---

## Live Cloud Deployment (AWS EC2 & Cloudflare)

ArthSetu is deployed and running live on an AWS EC2 instance in `ap-south-1` (Mumbai) with full end-to-end HTTPS access:

- **Public HTTPS Gateway (Voice & Microphone Enabled):** [https://insert-weed-asset-bargains.trycloudflare.com](https://insert-weed-asset-bargains.trycloudflare.com)
- **Direct Cloud IP Link:** [http://13.206.235.248](http://13.206.235.248)
- **AWS Region:** `ap-south-1` (Asia Pacific Mumbai)
- **Instance Type:** `t3.medium` (2 vCPU, 4GB RAM)
- **Security Group:** `arthsetu-web-sg` (Ports 80 HTTP, 443 HTTPS, 22 SSH)

### Deployment Architecture on EC2

```
                       User / External Browser
                                  │
                                  ▼
      ┌────────────────────────────────────────────────────────┐
      │  Cloudflare Edge Tunnel (Valid Public HTTPS / TLS)      │
      │  https://insert-weed-asset-bargains.trycloudflare.com   │
      └───────────────────────────┬────────────────────────────┘
                                  │ proxy: 127.0.0.1:80
                                  ▼
      ┌────────────────────────────────────────────────────────┐
      │  Nginx Reverse Proxy (:80)                             │
      │   ├── /api/  ──────▶ FastAPI / Uvicorn (:8000)         │
      │   ├── /health ─────▶ FastAPI / Uvicorn (:8000)         │
      │   └── /      ──────▶ Next.js SSR / PWA (:3000)         │
      └────────────────────────────────────────────────────────┘
```

> **Why HTTPS is Mandatory for Voice Accessibility:** Modern mobile and desktop browsers (Chrome, Safari, Edge, Android WebView) strictly block the Web Speech API and microphone input on insecure HTTP origins. The Cloudflare secure tunnel provides an end-to-end encrypted HTTPS gateway so voice dictation, speech recognition, and audio synthesis work smoothly out-of-the-box on any device.

### Managed Systemd Services

On the host, all components are monitored and auto-restarted via `systemd`:
- `arthsetu-backend.service`: FastAPI ASGI application running on `127.0.0.1:8000`
- `arthsetu-frontend.service`: Next.js production server running on `127.0.0.1:3000`
- `arthsetu-tunnel.service`: Cloudflare tunnel daemon bridging port 80 to the public web
- `nginx.service`: High-performance HTTP reverse proxy routing frontend and backend APIs

---

## Getting Started Locally

### Prerequisites

- Python 3.9+ (Python 3.10 or 3.11 recommended)
- Node.js 18+ and npm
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
   # Edit .env with your keys (GROQ_API_KEY, GEMINI_API_KEY, etc.)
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
