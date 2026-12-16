# Datasets & Public Sources Used in Vaada

Vaada combines **curated real open benchmark slices** (for cross-domain evaluation and schema validation) with **clearly labeled fictional Indian boutique & small-business data** (for customer privacy) and **live open weather data**.

---

## 1. Live & Bundled Open Datasets

| Source | Type | Where Used | License / Access |
|---|---|---|---|
| **HuggingFace: `rjac/e-commerce-customer-support-qa`** | Real customer return, delivery, CoD refund & appliance/product issue dataset (25-row curated slice in `backend/app/seed/external_benchmarks/hf_ecommerce_returns_sample.json`) | ReturnSense return-category classification benchmark (`GET /datasets`) | Public HuggingFace Dataset |
| **HuggingFace: `bitext/Bitext-customer-support-llm-chatbot-training-dataset`** | Real customer order, shipping & refund utterance dataset (25-row curated slice in `backend/app/seed/external_benchmarks/hf_bitext_orders_refunds.json`) | Vaada & ShopShield intent extraction benchmark (`GET /datasets`) | Public HuggingFace Dataset |
| **Open-Meteo Weather Forecast API** (`https://api.open-meteo.com`) | Live 5-day precipitation & temperature forecast for Guntur (`16.3067, 80.4365`) and Vijayawada (`16.5062, 80.6480`) | BazaarBrain rainfall risk detection (`GET /bazaar`) | Open Data (CC BY 4.0), zero-key |

---

## 2. Verified Kaggle & HuggingFace Reference Sources (for Extended Training / Evaluation)

- **Indian Retail & Festival Demand (BazaarBrain)**
  - Kaggle *Indian Festival E-Commerce Sales Analytics* (festival campaigns, categories, discounts, returns)
  - Kaggle *Retail Store Inventory Forecasting Dataset* (daily store demand with weather & holiday features)
  - Kaggle *Retail Sales Dataset (India)* (~4,300 Indian e-commerce orders, 2020–2024)
- **Returns & Supplier Quality (ReturnSense)**
  - Kaggle *Product Return Reasons* (text classification of standardized customer return causes)
  - Kaggle *Synthetic E-Commerce Returns Management Dataset* (return reasons, rework costs, logistics loss)
  - Kaggle *Manufacturing Defects / Product Defect Detection Datasets*
- **Delivery Delays (Vaada)**
  - Kaggle *DataCo Smart Supply Chain for Big Data Analysis* (`Late Delivery Risk`, scheduled vs actual shipping days)
  - Kaggle *E-Commerce Delivery, Logistics & Shipping Analytics*
- **Transaction & Invoice Anomalies (ShopShield)**
  - Kaggle *Procurement Invoice Fraud Dataset* (supplier profiles, invoice discrepancies)
  - HuggingFace `santosh3110/credit_card_fraud_transactions` & `apex0data/ecommerce-fraud-detection-synthetic-10k-sampl`

---

## 3. Fictional Synthetic Indian Business Data (Privacy-Safe)

All shop profiles, customer names, phone IDs (`+91-90000-...`), order records, and ledger entries in `backend/app/seed/synthetic.py` are **100% synthetic**:
- **Lakshmi Boutique, Guntur** (`shop_lakshmi_boutique`) — tailoring & embroidery delays, Meena/Kavitha fit preferences, Surat Silk Mills defects, Guntur festivals/rain, counter & vendor discrepancies.
- **Ananya Tailors, Vijayawada** (`shop_ananya_tailors`) — independent isolated bank proving zero cross-shop leakage.
- **Sri Sai Furniture & Appliances, Guntur** (`shop_sri_sai_furniture`) — demonstrates Vaada + ReturnSense + BazaarBrain + ShopShield working beyond tailoring across custom furniture & appliance installation.
