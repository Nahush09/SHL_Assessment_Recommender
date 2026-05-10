# Approach

This submission uses a deterministic retrieval agent rather than an external LLM at serving time. That keeps latency under the 30 second evaluator limit, avoids API-key/deployment fragility, and guarantees every recommendation URL comes from the scraped SHL catalog.

## Catalog and Retrieval

The scraper reads SHL Product Catalog pages with `type=1`, which corresponds to Individual Test Solutions. It stores assessment name, URL, test type, description, job levels, languages, and duration in `data/catalog.json`. Pre-packaged Job Solutions are not scraped.

The retrieval layer tokenizes the full stateless conversation, expands a small set of role synonyms, and scores catalog records by name, description, job level, and requested test type. Test type intent maps common user language to SHL type codes: technical/skills to `K`, personality/behavior to `P`, aptitude/reasoning to `A`, simulations to `S`, situational judgement to `B`, and so on. The top 1 to 10 records become the shortlist.

## Conversation Policy

The API accepts the complete history on every request and stores no session state. The agent handles:

- Clarification: vague messages such as “I need an assessment” return no recommendations and ask for role plus skills or traits.
- Recommendation: once role or skill context is present, it returns up to 10 catalog-grounded assessments.
- Refinement: changed constraints are handled by re-ranking the complete conversation, so “add personality” boosts `P` assessments without starting over.
- Comparison: explicit compare/difference/versus requests locate assessment names in the catalog and answer only from scraped catalog fields.
- Refusal: off-topic, legal/hiring-advice, and prompt-injection style requests return a refusal with an empty recommendation list.

## Evaluation

The included tests check schema compliance, readiness, vague-query clarification, catalog URL grounding, refinement behavior, and off-topic refusal. During iteration, I used assignment-like conversations for Java developer, personality refinement, and OPQ comparison. What did not work well was relying on a live LLM for selection: it made schema compliance and catalog-only guarantees more fragile. Deterministic retrieval is simpler, faster, and easier to defend.
