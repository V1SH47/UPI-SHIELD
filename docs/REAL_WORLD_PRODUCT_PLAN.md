# UPI Shield: real-world product plan

## Product target

UPI Shield is intended to serve three groups:

1. **Consumers:** identify common social-engineering warning signs and get official reporting steps.
2. **Merchants and fintech teams:** review payment risk in their own authorized transaction stream, with an auditable human review path.
3. **Banks and UPI providers:** evaluate a transaction before authorization and return a risk signal to the provider's payment flow.

These are three different operating contexts. A consumer checklist can work without seeing a bank transaction. A merchant tool needs merchant-authorized events and labels. A bank or provider screening service needs an approved integration and low-latency access to provider signals. One model trained on a public CSV cannot safely serve all three.

## What works in this build

- `/safety/check` is a public consumer guidance page. It asks about behavior such as a request to disclose a PIN or OTP, install a remote-access app, scan a QR code and enter a PIN to supposedly receive money, or approve a payment request described as incoming money.
- The page returns a plain-language warning and next steps. It does not verify a person, QR code, or transaction. It does not ask for payment credentials and does not save submitted answers in the app database.
- Existing transaction scoring remains a research demonstration using PaySim, a synthetic mobile-money simulator dataset. Its predictions are not UPI risk decisions and must not be used to approve, deny, or block payments.
- This repository has no bank or PSP connection, production transaction feed, merchant onboarding, or live alert delivery.

## What online data is available

RBI's Payment System Indicators provide payment and reported-fraud statistics in aggregate. Those figures are useful for context and trend charts, but they are not a row-level, labeled transaction feed suitable for training a transaction model.

Some public projects advertise a 2024 UPI CSV with transaction-level fields and a `fraud_flag`. The provenance is not established: a catalog describes the named dataset as synthetic, while public analysis projects describe it as simulated and question whether its fraud labels contain a learnable signal. Treat it as unverified research material, not genuine bank evidence. This project should not switch to it or describe it as real UPI customer data without a provenance statement, license, and independent label audit.

## Merchant and fintech path

1. Keep the current PaySim model isolated and visibly labeled as a research demo.
2. Add a merchant sandbox that accepts only generated examples or merchant-owned, explicitly authorized test files. Make it impossible to mistake sandbox scores for production decisions.
3. For a pilot, obtain a written data agreement and a secure feed from a merchant or acquirer. Define the event schema, permitted use, retention, access, label definition, and incident process before importing data.
4. Build a separate model only after data quality, label delays, fraud prevalence, and chargeback/confirmation outcomes can be measured. Validate it on a later time period and report false-alert and missed-fraud rates at merchant-relevant thresholds.
5. Start as a review aid with audit logs and human override. Do not block a payment until the partner has approved the operating policy and performance evidence.

## Bank and UPI provider path

The bank-connected service needs a partner to supply authorized events and participate in integration and operational review. NPCI's published guidance says a TPAP seeks onboarding through a sponsor bank, and merchants accepting UPI partner with an acquiring bank. NPCI also says standalone use of UPI APIs for purposes other than their intended use requires specific approval. This local project has neither relationship nor approved API access, so a real-time bank or UPI decision endpoint cannot be enabled from this repository alone.

After a partner is secured, a provider adapter can be designed against that partner's actual interface: authenticated transport, signed event identity, idempotency, strict timeouts, safe fallback behavior, minimal data retention, monitoring, and a documented human escalation path. The adapter should remain disabled until the partner approves a sandbox and credentials.

## Work needed from the project owner

- For the consumer checker: no account, credential, UPI ID, or dataset is needed to run it locally.
- For merchant production use: introduce a merchant, acquirer, or fintech partner able to authorize a pilot and provide a documented data contract plus lawful sample data.
- For real-time provider screening: introduce a bank/PSP/TPAP sponsor-side technical contact and obtain their approved sandbox/API specification, security requirements, and onboarding path.
- Do not send passwords, PINs, OTPs, private API keys, or customer records through chat. Put test secrets only in a private local secret store or `.env` file and use synthetic test examples until partner approval.

## Public references checked

- [NPCI UPI FAQs](https://www.npci.org.in/what-we-do/upi/faqs): UPI provider and merchant onboarding guidance.
- [NPCI UPI API usage circular](https://www.npci.org.in/uploads/UPI_OC_No_215_A_FY_2025_26_Guidelines_on_usage_of_UPI_AP_Is_51f4521ef0.pdf): member API usage and approval constraints.
- [NPCI fraud awareness](https://www.npci.org.in/fraud-awareness): scam warning signs, including QR and fake reward tactics.
- [RBI Payment System Indicators](https://rbi.org.in/SCRIPTs/PSIUserView.aspx?Id=65): aggregate payment and reported-fraud statistics; the page notes that the fraud figures do not include attempts.
- [Kaggle UPI Transactions 2024 listing](https://www.kaggle.com/datasets/skullagos5246/upi-transactions-2024-dataset) and [a public project using the file](https://github.com/MohammedMutee/upi-fraud-detection): dataset candidate whose synthetic/simulated provenance and labels need independent verification.
