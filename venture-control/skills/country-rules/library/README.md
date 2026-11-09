# Rules library, starting copy

Shipped with Venture 0.13.0 and read on 2026-11-08. knowledge-curator copies this folder to `Business/Library/` once, at setup; from then on that copy is the one that counts, and the monthly library-refresh procedure keeps it current. Format and citation rules: the rules-library skill. Layers and the template for a new country: the country-rules skill. Nothing here is legal or tax advice.

| Layer | Entries | With an official link | Explainer only | No link read yet |
|---|---|---|---|---|
| EU | 18 | 14 | 1 | 3 |
| DE | 17 | 4 | 10 | 3 |
| ES | 19 | 8 | 10 | 1 |

`_template/` holds one empty entry per topic of the country topic list (16 files).

## Entries without an official link

These entries cite an explainer only, or nothing anyone has read yet (`checked: null`, status `pending`). They are why DE and ES are covered but not yet supported (country-rules). Each one is a task for the next refresh.

### EU

- `eu-gdpr-art14-notice`: explainer only
- `eu-breach-72h`: no link read yet (checked: null)
- `eu-marketing-consent`: no link read yet (checked: null)
- `eu-late-payment`: no link read yet (checked: null)

### DE

- `de-register`: explainer only
- `de-vat-small-business`: explainer only
- `de-income-tax-withholding`: no link read yet (checked: null)
- `de-e-invoices`: explainer only
- `de-records`: explainer only
- `de-side-job`: explainer only
- `de-insurance`: explainer only
- `de-legal-notice`: explainer only
- `de-late-payment`: explainer only
- `de-contract-types`: explainer only
- `de-grants`: no link read yet (checked: null)
- `de-authorities`: no link read yet (checked: null)
- `de-vat-non-eu-clients`: explainer only

### ES

- `es-vat`: explainer only
- `es-income-tax-withholding`: explainer only
- `es-e-invoices-b2b`: explainer only
- `es-status-risk`: explainer only
- `es-insurance`: explainer only
- `es-legal-notice`: explainer only
- `es-late-payment`: explainer only
- `es-contract-types`: no link read yet (checked: null)
- `es-grants`: explainer only
- `es-vat-non-eu-clients`: explainer only
- `es-tax-calendar`: explainer only

## Links still to verify

Candidate links nobody has read yet. They are leads for the refresh and are never cited as checked.

### EU

- `eu-dpa-processor-clauses`: https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng
- `eu-gdpr-art14-notice`: https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng
- `eu-breach-72h`: https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng
- `eu-marketing-consent`: https://eur-lex.europa.eu/eli/dir/2002/58/oj/eng
- `eu-late-payment`: https://eur-lex.europa.eu/eli/dir/2011/7/oj/eng

### DE

- `de-register`: https://www.gesetze-im-internet.de/ao_1977/__138.html, https://www.gesetze-im-internet.de/estg/__18.html
- `de-vat-small-business`: https://www.gesetze-im-internet.de/ustg_1980/__19.html
- `de-income-tax-withholding`: https://www.gesetze-im-internet.de/estg/__37.html
- `de-e-invoices`: https://www.gesetze-im-internet.de/ustg_1980/__14.html
- `de-records`: https://www.gesetze-im-internet.de/ao_1977/__147.html
- `de-side-job`: https://www.gesetze-im-internet.de/hgb/__60.html, https://www.gesetze-im-internet.de/burlg/__8.html, https://www.gesetze-im-internet.de/arbzg/__3.html
- `de-legal-notice`: https://www.gesetze-im-internet.de/ddg/__5.html
- `de-late-payment`: https://www.gesetze-im-internet.de/bgb/__286.html, https://www.gesetze-im-internet.de/bgb/__288.html
- `de-contract-types`: https://www.gesetze-im-internet.de/bgb/__611.html, https://www.gesetze-im-internet.de/bgb/__631.html
- `de-authorities`: https://www.elster.de/, https://www.bzst.de/
- `de-vat-non-eu-clients`: https://www.gesetze-im-internet.de/ustg_1980/__3a.html
- `de-tax-calendar`: https://www.gesetze-im-internet.de/ustg_1980/__19.html

### ES

- `es-tax-calendar`: https://sede.agenciatributaria.gob.es/Sede/presentacion-declaraciones-calendario-contribuyente.html, https://sede.agenciatributaria.gob.es/Sede/procedimientoini/G414.shtml
