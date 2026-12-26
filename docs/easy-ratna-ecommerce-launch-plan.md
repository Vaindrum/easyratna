# Easy Ratna: end-to-end e-commerce website plan

**Prepared:** 26 December 2026
**Purpose:** Launch a dependable, economical direct-to-customer store for crystals, puja samagri, and spiritual gifts, while continuing Amazon and Flipkart sales.

## 1. Recommendation

Yes, a fully self-coded site is a good option when control of the product and technology is a priority and the family has budget for ongoing engineering and operations. It is not automatically cheaper for a small shop: the business will own the code for catalog, stock, orders, checkout, and support workflows, plus the work to keep it secure and compatible with external services.

**Recommended custom stack:** Django with PostgreSQL, server-rendered responsive templates, and lightweight JavaScript/HTMX where interaction needs it; recheck the current LTS when implementation starts. Build a custom Easy Ratna storefront and product/order admin workflow. Django's admin is designed for internal, model-centric management and can cover initial catalog and order operations. [Django admin documentation](https://docs.djangoproject.com/en/5.2/ref/contrib/admin/) · [Django release support](https://www.djangoproject.com/download/)

This is a custom application, with managed infrastructure and specialist providers for payments, shipping, email, and cloud storage. Keep it as a modular monolith with one web app and one background worker. Avoid splitting it into microservices at this scale. The application must never store card details; Razorpay remains the payment processor while the custom code handles signed payment responses and webhooks.

## 2. Scope assumptions

The estimate below assumes:

- India-only launch, one dispatch location, and prices in INR.
- About 50–100 initial sellable SKUs, with product information available in a spreadsheet.
- Existing Easy Ratna branding and a domain that the family can access.
- Guest checkout, standard product variants, one warehouse, one currency, and normal domestic delivery.
- Amazon and Flipkart remain active; the custom app will maintain the canonical stock ledger and synchronize stock/order events through their seller APIs, subject to access approval.
- The owner or family supplies product decisions, accurate claims, photos, policies, and order support.

If API credentials are unavailable at kickoff, use a controlled interim stock workflow with a safety buffer and daily reconciliation. Do not claim automatic sync until it is tested. International selling, multiple warehouses, subscriptions, loyalty, wholesale pricing, and a native mobile app are outside this first release.

## 3. Proposed architecture and stack choice

### Selected stack

| Layer | Choice | Why it fits this store |
| --- | --- | --- |
| Language and backend | Python + Django (supported LTS at project start) | A single mature framework provides routing, forms, sessions, authentication, ORM, migrations, security protections, and an internal admin. This minimizes custom plumbing for the catalog, orders, and staff workflows. |
| Public presentation | Django server-rendered HTML templates, responsive CSS, and small JavaScript/HTMX enhancements | Product and category pages are crawlable without a large client-side app. The interactive parts are a normal catalog/cart/checkout, so a full SPA does not add enough value to justify a second presentation layer. |
| Staff presentation | Django Admin first, with a small custom operations screen for high-frequency order/fulfilment tasks | Product edits and simple order views are model-centric. Django documents its admin as an internal management tool; build custom views where staff need a guided process. [Django admin docs](https://docs.djangoproject.com/en/5.2/ref/contrib/admin/) |
| Persistence | PostgreSQL | Orders, line items, SKUs, stock reservations, payment references, returns, and shipment records are linked records. Transactions and database constraints help keep checkout and stock changes all-or-nothing. [PostgreSQL transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html) · [PostgreSQL constraints](https://www.postgresql.org/docs/current/ddl-constraints.html) |
| Product media | S3-compatible object storage behind a CDN | Keep images and other large files outside the relational database. Store only object keys and metadata in PostgreSQL. |
| Background work | Durable managed queue + a Django worker, using the same code release | Webhook processing, marketplace synchronization, shipment updates, and customer messages need retries and must keep working when an external API is briefly unavailable. |
| External services | Razorpay, shipping aggregator such as Shiprocket, Amazon SP-API, Flipkart Seller APIs, transactional email, and consent-based WhatsApp provider | Keep specialist payment, delivery, and marketplace networks with their operators. Custom code owns Easy Ratna's business rules and the integrations. |
| Hosting | DigitalOcean App Platform dynamic service and worker in Bangalore (BLR), Managed PostgreSQL in BLR, Spaces object storage, and Cloudflare DNS/CDN/TLS | This gives the custom Django app and database an India region with a managed app runtime and simple Git deployment. |

Django 5.2 is the current LTS with security and data-loss fixes through April 2028; confirm the supported LTS again at project kickoff and choose the newest compatible patch release. [Django supported releases](https://www.djangoproject.com/download/)

### Detailed layered architecture

```mermaid
flowchart TB
  subgraph L1[1. Presentation layer - customer and staff]
    Customer[Mobile and desktop browser]
    Google[Search engine crawler]
    Staff[Owner and staff browser]
    UI[Responsive HTML templates, CSS, small JavaScript]
    AdminUI[Django Admin plus custom fulfilment screens]
    Customer --> UI
    Google --> UI
    Staff --> AdminUI
  end

  subgraph L2[2. Edge and delivery layer]
    DNS[Domain DNS]
    Edge[CDN, WAF, TLS, rate and request limits]
    Proxy[Reverse proxy and static asset delivery]
    DNS --> Edge --> Proxy
  end

  subgraph L3[3. Application hosting - India region]
    Web[Container: Django web app behind Gunicorn]
    Worker[Container: background worker from same release]
    Queue[Durable managed job queue]
    Secrets[Secrets manager]
    Monitor[Logs, metrics, error reporting, alerts]
    Proxy --> Web
    Web --> Queue --> Worker
    Secrets --> Web
    Secrets --> Worker
    Web --> Monitor
    Worker --> Monitor
  end

  subgraph L4[4. Application and domain layers]
    Views[Presentation: URL routes, views, templates, validation]
    Services[Application services: browse, reserve, checkout, refund, fulfil, reconcile]
    Domain[Domain rules: SKU, pricing, inventory ledger, order state machine]
    Adapters[Integration adapters: payments, shipping, marketplaces, messaging]
    Web --> Views --> Services --> Domain
    Services --> Adapters
    Worker --> Adapters
  end

  subgraph L5[5. Persistence layer]
    DB[(Managed PostgreSQL)]
    Media[(Object storage for product images)]
    Backup[Encrypted backups and restore points]
    Domain --> DB
    UI -. image URLs .-> Media
    DB --> Backup
    Media --> Backup
  end

  subgraph L6[6. External providers]
    Pay[Razorpay hosted checkout]
    Ship[Shipping aggregator and couriers]
    AMZ[Amazon SP-API]
    Flip[Flipkart Seller APIs]
    Msg[Email and opted-in WhatsApp]
    Adapters <--> Pay
    Adapters <--> Ship
    Adapters <--> AMZ
    Adapters <--> Flip
    Adapters --> Msg
    Pay -. signed webhook .-> Web
    Ship -. tracking webhook .-> Web
  end

  subgraph L7[7. Build, release, and operations]
    Git[Git repository]
    CI[CI checks: tests, lint, dependency and security scan]
    Registry[Container image registry]
    Stage[Staging: sandbox credentials and test data]
    Prod[Production: live credentials]
    Git --> CI --> Registry --> Stage --> Prod
    Prod -. deployed web and worker .-> Web
    Prod -. deployed worker .-> Worker
    Monitor --> OnCall[Named maintainer and incident runbook]
  end
```

**Request flow:** the CDN serves cached public images and static assets. A product-page request reaches the Django web app, which reads catalog data from PostgreSQL and returns server-rendered HTML. Search engines receive the same meaningful page content. Cart and checkout requests use server-side application services; customer-specific pages are not publicly cached.

**Order and stock flow:** checkout validates price and delivery details, then makes a short stock reservation inside a PostgreSQL transaction. The application creates a payment order with Razorpay. A signed return and webhook are verified on the server and deduplicated; only confirmed payment moves the order to paid and stock to sold. COD orders follow an explicit accepted/dispatch state. Shipping labels/tracking and marketplace updates run as queued, retryable jobs.

**Marketplace flow:** the database is the canonical stock ledger. A worker sends stock/listing changes to Amazon and Flipkart and imports relevant order/return events where API access permits. Each SKU stores its marketplace identifiers. If either API access or events are not approved, use a safety stock buffer and a daily reconciliation runbook until that integration is ready. [Amazon SP-API onboarding](https://developer-docs.amazon/sp-api/docs/onboarding-overview) · [Flipkart Seller APIs](https://seller.flipkart.com/api-docs/index.html)

### Hosting, domain, and email

Use **DigitalOcean App Platform in Bangalore (BLR)** for the Django web service and worker, **Managed PostgreSQL in BLR**, and **Spaces in BLR** for product photos. App Platform's dynamic services, managed PostgreSQL, and Spaces are listed as available in Bangalore. [DigitalOcean regional availability](https://docs.digitalocean.com/platform/regional-availability/) The platform handles container runtime infrastructure and Git based deployment; it keeps the team out of Kubernetes and host OS patching.

Start with one modest web container, one small worker container, one single-node managed PostgreSQL cluster, and one media bucket. Load-test before launch. DigitalOcean lists PostgreSQL from $15/month for a 1 GiB single node; its high availability option starts with a $30/month primary and a matching $30/month standby. The single node has daily backups and seven-day point-in-time recovery, but does not provide high availability. [Managed PostgreSQL pricing](https://docs.digitalocean.com/products/databases/postgresql/details/pricing/)

DigitalOcean currently lists App Platform container sizes from $5/month for 1 vCPU/512 MiB and $10/month for 1 vCPU/1 GiB. Spaces starts at $5/month with a built-in CDN. These prices are base components: worker size, staging, taxes, extra transfer, and support/security add-ons change the total. [App Platform pricing](https://www.digitalocean.com/pricing/app-platform) · [Spaces pricing](https://docs.digitalocean.com/products/spaces/details/pricing/)

The artwork shows **easyratna.com**. First confirm the business owns it and can access the registrar account, renewal settings, billing contact, and recovery email. Use `www.easyratna.com` as the canonical public address and redirect the apex domain to it. If the current registrar is secure and its renewal price is acceptable, leave the domain there and point DNS to Cloudflare. If transferring, Cloudflare Registrar charges registry/ICANN cost without markup and supports DNSSEC. [Cloudflare Registrar](https://developers.cloudflare.com/registrar/)

Cloudflare DNS can point the domain to App Platform, which can then verify the domain and provision TLS. Preserve all existing mail `MX`, `SPF`, `DKIM`, and `DMARC` records when changing nameservers. Keep recovery and billing access under the business owner's account. Do not register another domain unless the existing `.com` is unavailable or the owner chooses a defensive `.in` registration that redirects to the primary domain.

### Why Django + PostgreSQL over the alternatives

- **React is a UI library, not a complete application stack.** React itself leaves routing and data fetching choices to the app. The React docs recommend starting a full app with a framework. [React guidance](https://react.dev/learn/creating-a-react-app)
- **Next.js + TypeScript + PostgreSQL is a strong alternative** if the implementation team is much stronger in React/TypeScript or the customer experience needs rich client interactions. Next.js gives server-rendered React and route handlers. It still needs an operational backend design, durable worker for jobs, and custom staff tools; Next.js describes its backend layer as a BFF and says it is not a full backend replacement. [Next.js backend guidance](https://nextjs.org/docs/app/guides/backend-for-frontend)
- **React + Express + MongoDB is not the default here.** Express is intentionally minimal and expects the team to choose and assemble more features. MongoDB can run multi-document ACID transactions, so stock/order workflows are possible; however, the frequent links between SKU, stock movements, reservations, orders, payment events, and shipments fit relational tables and SQL reporting naturally. MongoDB's own modeling guidance highlights consistency decisions for frequently updated inventory data. [Express](https://expressjs.com/en/) · [MongoDB transactions](https://www.mongodb.com/docs/manual/core/transactions/) · [MongoDB data modeling](https://www.mongodb.com/docs/manual/data-modeling/best-practices/)
- **Spring Boot/Java and ASP.NET Core/C# are capable production choices.** If the assigned team already has strong experience in one of them, its hiring and maintenance advantage could outweigh Django's integrated admin. With no established team stack, Django requires less custom backoffice code for this catalog and its staff workflows. [Spring Boot reference](https://docs.spring.io/spring-boot/reference/) · [ASP.NET Core overview](https://learn.microsoft.com/en-us/aspnet/core/overview?view=aspnetcore-11.0)
- **C is a poor fit for this application.** Its lower-level control does not buy useful performance at this store's expected scale and would require much more custom web, database, security, and integration plumbing.
- **PostgreSQL over MongoDB:** product copy can include flexible optional attributes using a JSON column, while prices, SKU identity, stock, order lines, payment state, and shipment records remain structured and constrained. The important stock reservation and order state changes can be grouped into transactions. MongoDB supports transactions too; PostgreSQL is selected because these core operations are relational and the reporting/reconciliation queries will join them often.

The choice assumes the family does not already have an experienced Java, .NET, or TypeScript engineer committed to maintain this site. If that team skill exists, keep the same architecture and data guarantees while using the team's strongest supported framework.

### Application modules

Use one Django codebase divided into catalog, inventory, cart/checkout, orders, payments, shipping, marketplace adapters, content, and admin modules. PostgreSQL is the system of record. Start with database search and add a separate search engine only if actual catalog size/search measurements justify it.

### Git repository and code boundaries

Use a **single-repository modular monolith**. Organize code by business capability, not by separate frontend/backend/admin repositories. The customer pages, staff screens, Django admin registrations, business services, and integration adapters share one codebase and one release. Run the web server and background worker as separate processes/containers from the same tagged image.

```text
easy-ratna/
├── manage.py
├── pyproject.toml                 # dependencies and tool configuration
├── uv.lock                        # or the selected package manager's lockfile
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── local.py
│   │   ├── staging.py
│   │   └── production.py
│   ├── urls.py                    # root URL composition
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── storefront/                # home, navigation, public composition
│   ├── catalog/                   # products, categories, variants, SKU data
│   ├── inventory/                 # stock ledger, reservations, adjustments
│   ├── checkout/                  # cart, address, delivery choice, checkout
│   ├── orders/                    # order state machine, order lines, returns
│   ├── payments/                  # payment attempts, refunds, webhook receipts
│   ├── fulfilment/                # shipments, labels, tracking, COD status
│   ├── marketplace_sync/          # shared sync contracts and reconciliation
│   │   ├── amazon/                # SP-API adapter
│   │   └── flipkart/              # Seller API adapter
│   ├── content/                   # homepage sections, FAQs, policy pages
│   ├── notifications/             # email and opted-in WhatsApp outbox
│   └── backoffice/                # guided staff workflows across domains
├── templates/
│   ├── base.html
│   ├── storefront/
│   ├── catalog/
│   ├── cart/
│   ├── checkout/
│   ├── orders/
│   └── emails/
├── static/
│   ├── src/css/
│   ├── src/js/
│   └── dist/                      # generated assets; build output only
├── tests/
│   ├── integration/
│   └── e2e/
├── infra/                         # container and selected-host deployment config
├── scripts/                       # safe import/reconciliation/maintenance tools
├── docs/                          # architecture, runbooks, decisions, API notes
├── .github/workflows/             # CI and deployment workflows
├── Dockerfile
├── compose.yaml                   # local app + local PostgreSQL
└── .env.example                   # names/placeholders only; never real secrets
```

Inside each domain app, use a consistent small layout such as `models.py`, `services.py`, `selectors.py`, `views.py`, `forms.py`, `urls.py`, `admin.py`, `tasks.py`, and `tests/`. Keep domain rules in services/models; views handle HTTP and templates, while `selectors.py` holds read/query logic. Split a file into a package only when it is genuinely getting hard to navigate.

Boundary rules:

- `catalog` owns product and SKU definitions. `inventory` owns quantities and their immutable movement history; checkout and marketplace code call inventory services instead of writing stock directly.
- `orders` owns order states and order lines. `payments` owns payment/refund records and verified gateway events. `fulfilment` owns shipment state and tracking events.
- `marketplace_sync` converts external Amazon/Flipkart payloads to internal commands. Provider-specific authentication and payload mapping stay inside each adapter. External IDs and sync outcomes are persisted for reconciliation.
- Public templates belong to the relevant feature or shared `templates/` paths. Django `admin.py` registrations sit with each domain app. `backoffice` contains only guided cross-domain staff journeys; it does not duplicate catalog/order models.
- Customer accounts are optional. Guest checkout can use signed sessions and order references; introduce a dedicated account module if customer login, saved addresses, or account features are approved.
- Keep `common` small and technical (shared base models, IDs, errors). Do not let it become a second business-logic layer.
- Commit Django migrations and lockfiles. Keep uploaded media, database files/dumps, secrets, local `.env`, build caches, and generated customer exports out of Git.

Use short-lived feature branches and pull requests into protected `main`. CI should check code style, static analysis, tests, dependency/security reports, and production build. Merge deploys to staging; a tagged, approved release promotes the same container image to production with a backup, migration step, smoke checks, and rollback instructions.

**Why not microservices:** this store needs strong consistency between checkout, stock, and order state, while expected launch volume is modest. One PostgreSQL transaction and one code release are easier to reason about. The worker is a separate runtime process for jobs, but it shares the repo, domain services, database, and release; that is not a separately owned microservice. Split a capability into a service only after a concrete scaling, isolation, or team-ownership need appears.

### Provider integrations

- **Payments:** integrate Razorpay hosted checkout. Create the gateway order on the server, verify the returned signature server-side, verify webhook signatures, deduplicate event IDs, and reconcile settlement records. [Razorpay integration](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps) · [Razorpay webhooks](https://razorpay.com/docs/webhooks)
- **Shipping:** integrate an aggregator such as Shiprocket for rates, labels, tracking, COD status, and delivery exceptions. Price delivery from real parcel dimensions/weight, pickup PIN, destinations, COD, and returns. [Shiprocket pricing](https://www.shiprocket.in/pricing/)
- **Marketplace inventory:** implement queued adapters for Amazon SP-API and Flipkart Seller APIs after confirming the seller accounts' permissions, API onboarding, and event/notification availability.
- **Messaging and measurement:** send order messages through transactional email and consent-based WhatsApp. Use Search Console and privacy-conscious analytics; do not place customer details in analytics events.

### Production engineering

- **Commerce integrity:** define the order state machine and inventory ledger before checkout code. Reserve stock in a database transaction, release it on timeout/failure, and decrement exactly once after verified prepaid payment or accepted COD. Protect payment and marketplace event handling against retries and duplicate messages.
- **Repository and environments:** use Git, a locked dependency file, fake seeded local data, staging with sandbox credentials, and production with live secrets. Keep secrets, customer data, and production uploads out of source control. Never copy customer data to a developer machine or staging.
- **CI/CD:** on each change, run formatting, static checks, automated unit/integration tests, dependency/security checks, and a production build. Deploy to staging, run checkout and mobile smoke checks, take a pre-release backup, migrate the database, deploy a tagged release, and retain a documented rollback process.
- **Security:** enforce HTTPS, CSRF protection, secure cookies, staff MFA, role-based access, rate limits, strict validation, security headers, and least privilege. Keep card data with the gateway. Protect admin access and rotate API credentials when staff access changes.
- **Reliability:** process payment, shipment, and marketplace webhooks through durable jobs with signature checks, deduplication, retries, and alerts for failing work. Store enough event metadata to reconcile and replay safely.
- **Performance and accessibility:** server-render public product pages, cache only public catalog content, compress and resize images, and serve static media through a CDN. Check keyboard use, contrast, alt text, form labels, and mobile layouts.
- **Operations:** centralize error reporting without secrets or unnecessary personal data; monitor uptime, checkout failures, webhook failures, delayed stock sync, and queue depth. Back up the database daily and rehearse restores. Assign a named maintainer for security updates and incident response after handoff.

### Cost shape

There is no store platform subscription in this architecture. A low-end DigitalOcean setup is about **$35/month before tax** for a $10 web container, $5 worker, $15 single-node PostgreSQL, and $5 Spaces. Allow roughly **$45–65/month** for staging and practical launch sizing. High availability for PostgreSQL adds a matching standby and raises the database portion to about $60/month. Confirm exact BLR capacity and pricing in the account calculator before provisioning. [App Platform pricing](https://www.digitalocean.com/pricing/app-platform) · [PostgreSQL pricing](https://docs.digitalocean.com/products/databases/postgresql/details/pricing/) · [Spaces pricing](https://docs.digitalocean.com/products/spaces/details/pricing/)

Also budget for application development and maintenance, domain and email, gateway processing, shipping, and marketplace API or partner requirements. Razorpay currently lists a standard domestic gateway fee of 2% plus GST per successful transaction; the merchant's approved contract and payment methods determine the actual rate. [Razorpay pricing](https://razorpay.com/pricing/)

The application is self-coded; the operational infrastructure and payment/shipping networks still use managed providers. The business should plan for ongoing maintenance after launch because the family owns security updates, provider API changes, backups, and incident response.
## 4. Prerequisites to gather

### Business, finance, and access

- Confirm the business’s legal name, legal structure, PAN, GSTIN status, registered and pickup addresses, settlement bank account, and who can approve refunds.
- Have a CA confirm product-specific GST/HSN treatment, invoices, returns, interstate sales, and how the current marketplace setup applies to the independent site.
- Gather payment-gateway KYC documents and ensure the account owner can complete verification.
- Confirm ownership and registrar login for **easyratna.com** shown in the image; ensure recovery email/phone access belongs to the business.
- Set up a business email address and a shared password manager with MFA. Do not share registrar, gateway, or marketplace passwords over chat.

### Product data and assets

Create one clean product sheet with one row per sellable SKU:

- SKU, product title, category, short and full description, price, sale price, stock, and variant options.
- Product cost and approximate packed weight/dimensions for margin and shipping calculations.
- Tax/HSN inputs for CA review, country of origin where applicable, and required package declarations.
- Crystal material, size/weight, finish or treatment, and whether the photo shows the exact item or a representative example.
- Puja kit contents, count/quantity, use or handling notes, and any safety information.
- At least 4–6 useful photos per priority product: clean main image, scale/size view, detail, packaging, and in-use image where appropriate.
- Supplier/source records and evidence for factual claims such as “natural,” “certified,” or “authentic.”

Use category pages for crystals, puja samagri, complete kits, and gifts. Give each item a stable SKU so sales and inventory can reconcile across channels.

### Fulfilment and customer care

- Pickup address, packing materials, parcel dimensions, dispatch days, delivery SLA, serviceable PIN-code plan, and a process for damaged/lost shipments.
- Decide prepaid and COD rules, shipping thresholds, cancellations, returns/exchanges, and who handles the related costs.
- Name an owner for order review, packing, courier handoff, tracking exceptions, refund approvals, and customer questions.
- Set a support email, phone/WhatsApp channel, business hours, and escalation owner.

### Brand and content

- Original logo files, preferred colors/fonts, brand story, social links, and permission to reuse marketplace product photos/copy.
- Homepage copy, product descriptions, FAQs, shipping/returns text, and privacy notice.
- The supplied image is treated as business context and promotional artwork, not as an instruction document. Its claims, phone number, social links, and domain should be checked with the owner before they are published. In particular, describe spiritual traditions accurately and avoid promising medical or guaranteed healing outcomes; advertising claims should be supportable. [CCPA misleading-advertising guidelines](https://consumeraffairs.nic.in/sites/default/files/CCPA_Notification.pdf)

## 5. Build and launch phases

| Phase | Work and deliverable | Effort |
| --- | --- | ---: |
| 0. Discovery and access | Confirm workflows, catalog, margins, seller API permissions, provider integrations, visual direction, and operational owners. Produce scoped acceptance criteria and a cost worksheet. | 16–24 hours |
| 1. UX and data design | Design mobile-first journeys and data model for SKU, inventory movements/reservations, cart, orders, payments, shipments, and returns. | 24–36 hours |
| 2. Application foundation | Set up Django/PostgreSQL, code structure, authentication/roles, admin, migrations, local/staging environments, secrets, and CI/CD. | 32–48 hours |
| 3. Storefront and commerce | Build branded pages, catalog, search/filter, cart, guest checkout, order lifecycle, inventory reservations, receipts, and customer support flows. | 72–110 hours |
| 4. Provider integrations | Integrate Razorpay, shipping, transactional messages, Amazon SP-API, and Flipkart Seller APIs; add retries, reconciliation, and sync monitoring. | 60–100 hours |
| 5. Catalog and content | Clean and load priority SKUs, variants, product media, shipping data, reviewed descriptions, and policy content. | 24–44 hours |
| 6. Production readiness | Test core flows, permissions, security, accessibility, performance, API failure cases, backups/restore, monitoring, incident runbook, and release rollback. | 48–76 hours |
| 7. Pilot and launch | Run sandbox and controlled real-order pilots, reconcile settlements/stock, fix launch issues, publish, and monitor the first 2 weeks. | 16–24 hours |

**Total:** approximately **292–462 person-hours**. Plan around **330–430 hours** and **12–18 calendar weeks** with one experienced full-time engineer plus owner input and specialist review. This assumes API access and usable catalog data arrive early. Amazon/Flipkart API approval or mapping delays can add 2–5 weeks; missing product photos or unclean SKUs add effort. A second engineer can shorten elapsed time after the data model and interfaces are agreed, but will add coordination overhead.

The owner supplies product data, photos, policies, decisions, and order-operations input. An experienced engineer owns app code, integrations, CI/CD, and production support. A CA/legal adviser reviews tax, returns, privacy, and customer disclosures. Plan ongoing maintenance after launch, typically **8–16 hours/month** for updates, monitoring, API changes, and small fixes; actual support demand depends on sales volume and incident rate. Follow the framework's production checklist for settings, HTTPS, secrets, database access, and backups. [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)
## 6. Production launch checklist

- Domain uses HTTPS; live and staging environments are separate; backups have been tested by restoring to staging.
- Store is usable on common mobile widths; product photos, prices, stock, variants, and delivery expectations are correct.
- Payment test covers successful, abandoned, failed, refunded, and duplicate-notification cases. Real orders are not shipped until payment is verified.
- Shipping test covers prepaid, COD if enabled, label generation, tracking, NDR, returns, and COD settlement reconciliation.
- Marketplace stock/order sync is tested for both channels, including a simultaneous sale, cancellation, return, and low-stock threshold.
- Required store identity, contact, grievance, shipping, payment, refund/cancellation, privacy, and terms information is visible and reviewed. India’s Consumer Protection (E-Commerce) Rules include prominent entity/contact details and grievance handling requirements; ask a qualified adviser to confirm the exact application to the chosen business and store structure. [Official rules](https://consumeraffairs.nic.in/sites/default/files/E%20commerce%20rules_0.pdf)
- Confirm online product and package declarations for applicable pre-packaged goods, including required seller/manufacturer/importer, quantity, MRP, origin, and consumer-care details. [Department of Consumer Affairs Legal Metrology FAQ](https://consumeraffairs.nic.in/sites/default/files/file-uploads/latestnews/LM_FAQs.pdf)
- Privacy notice, data access, retention, and vendor agreements are reviewed against the staged commencement of India’s DPDP Act and Rules. [MeitY DPDP Rules, 2025](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf)
- Staff know how to handle order status, refunds, damaged goods, complaints, and account security. Customer data is only accessible to people who need it.

## 7. After launch

For the first month, check orders, stock mismatches, payment settlement, shipping costs, failed deliveries/RTO, support response time, checkout abandonment, and product-page conversion weekly. Keep a simple monthly profit view by SKU that includes marketplace commissions, direct gateway fees, shipping, packaging, returns, cloud spend, and advertising.

Automate only recurring manual work with a measured cost. Review cloud spend, gateway economics, marketplace sync health, and support load monthly; revisit capacity and architecture when orders or integrations materially increase.

## Sources and pricing check

Gateway and shipping prices were checked on 26 December 2026 and may change. Confirm eligibility, GST treatment, actual shipping quotes, seller API permissions, and contracted gateway pricing directly before purchase.

- [Django admin documentation](https://docs.djangoproject.com/en/5.2/ref/contrib/admin/)
- [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)
- [Django supported release schedule](https://www.djangoproject.com/download/)
- [DigitalOcean App Platform pricing](https://www.digitalocean.com/pricing/app-platform)
- [DigitalOcean Managed PostgreSQL pricing](https://docs.digitalocean.com/products/databases/postgresql/details/pricing/)
- [DigitalOcean Spaces pricing](https://docs.digitalocean.com/products/spaces/details/pricing/)
- [DigitalOcean regional availability](https://docs.digitalocean.com/platform/regional-availability/)
- [Cloudflare Registrar](https://developers.cloudflare.com/registrar/)
- [React guidance for building an app](https://react.dev/learn/creating-a-react-app)
- [Next.js backend guidance](https://nextjs.org/docs/app/guides/backend-for-frontend)
- [Express framework](https://expressjs.com/en/)
- [MongoDB transactions](https://www.mongodb.com/docs/manual/core/transactions/)
- [PostgreSQL transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html)
- [Spring Boot reference](https://docs.spring.io/spring-boot/reference/)
- [ASP.NET Core overview](https://learn.microsoft.com/en-us/aspnet/core/overview?view=aspnetcore-11.0)
- [Amazon SP-API onboarding](https://developer-docs.amazon/sp-api/docs/onboarding-overview)
- [Flipkart Seller APIs](https://seller.flipkart.com/api-docs/index.html)
- [Razorpay gateway pricing](https://razorpay.com/pricing/)
- [Shiprocket shipping pricing](https://www.shiprocket.in/pricing/)
- [Consumer Protection (E-Commerce) Rules, 2020](https://consumeraffairs.nic.in/sites/default/files/E%20commerce%20rules_0.pdf)
- [Consumer Affairs Legal Metrology FAQ](https://consumeraffairs.nic.in/sites/default/files/file-uploads/latestnews/LM_FAQs.pdf)
- [MeitY Digital Personal Data Protection Rules, 2025](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf)
