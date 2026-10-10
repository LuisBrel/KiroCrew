# Venture-type templates

These six files are native blank templates authored by Venture Control. Each one
holds the fields every venture proposal needs (customer segment, problem, offer,
channel, pricing hypothesis, first experiment, success metric, kill criteria,
founder hours per week, external dependencies) plus the fields its type adds:

- `content-channel.json`: a content channel; adds platforms and production cadence.
- `data-product.json`: a data product; adds data sources and licences, and refresh cadence.
- `digital-product.json`: a one-off digital product; adds format and refund policy.
- `micro-saas.json`: a small software subscription; adds hosting and data residency, and support load.
- `newsletter.json`: a newsletter; adds cadence and sponsorship policy.
- `service.json`: a done-for-you service; adds delivery capacity and scope boundaries.

The upstream `ventures/templates/*.yaml` files recorded in
`company/resource-provenance.v1.json` were not copied; these are written from
scratch for this app. research-opportunity-lead and knowledge-curator use them
when an opportunity becomes a venture proposal.

A filled template is a proposal, not venture evidence. Populate it from actual
research and finance work, never from invented customers, revenue or results. Its
false `external_effects_authorized` flag cannot be changed to manufacture host
authority: launching, spending, publishing and outreach remain Founder-controlled.
