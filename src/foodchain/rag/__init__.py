"""GraphRAG for FoodChain: graph-scoped context, community reports, grounded LLM answers.

Pipeline (adapted from Microsoft GraphRAG's local/global search to structured records):

    lot + question
      -> context.build_packet: k-hop + lateral graph walk -> numbered facts (F*) + text units (C*)
                               + community reports (R*) + rule-engine verdict (fixed)
      -> providers.*: LLM writes sentences, each citing F*/C*/R* ids
      -> validate.check: reject uncited / unknown ids / numbers not in context / forbidden claims
      -> cache: answers stored by packet hash; the kiosk reads them offline
"""
