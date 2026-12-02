# Article topics: the rule

Every article has exactly one topic. It decides the label on the article card, the filter on the Articles page and the link back from the article.

Pick the topic that describes **what the reader learns or what happened**, not the products the article mentions. A product being named never decides the topic on its own.

| Topic | Use it when the article is mainly about |
|---|---|
| Engine health | What debris does inside the engine: bearings, gearboxes, chip lights and detectors, filters, oil analysis, oil film, engine failures and their cost |
| Oil servicing | How oil is handled: opening cans, the screwdriver habit, storage, filling, spills, tools for the task, procedures and regulations for oil servicing |
| FOD awareness | FOD in the hangar and on the aircraft in general: waste, toolboxes, FOD culture, management's role, training, pilot-introduced FOD |
| Safety and environment | People and nature: oil exposure and toxicity (TCP), skin contact, spills into the environment, environmental fines |
| Client stories | A named operator, airline, air force or company and what they did or found (NetJets, Avincis, AAR, the Escadron Hélicoptère 01.065 squadron) |
| TheCanKey news | Something TheCanKey announces: new products, new dealers, events and trade shows, holidays, the NATO Stock Number, FAQs, year reviews |

If two topics fit, choose the one the headline is about. Add the article's path and topic to `content/article_topics.py` (or a `"topic"` field in a new article's JSON file). The build stops if a live article has no topic.
