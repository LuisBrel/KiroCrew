# Finance templates

Blank templates for the invoicing-and-collections skill. They hold no client data; a filled copy lives only in the
client's folder (`Business/Clients/{client}/05-finance/` for invoices and reminders, `04-projects/{project}/time/`
and `expenses/` for time and expenses) and the monthly export in `Business/Company/`.

- `{en,de,es}/invoice-de.md`: invoice for a seller registered in Germany (VAT, or the section 19 UStG note).
- `{en,de,es}/invoice-es.md`: invoice for a seller registered in Spain (IVA, and IRPF for Spanish business clients).
- `{en,de,es}/invoice-reverse-charge.md`: invoice to a business in another EU country.
- `{en,de,es}/invoice-outside-eu.md`: invoice to a business outside the EU.
- `{en,de,es}/reminder-1.md`, `reminder-2.md`, `reminder-3.md`: payment reminders at 3, 14 and 30 days after the
  due date.
- `invoice-register.json`, `time-log.json`, `expenses.json`, `adviser-export.json`: the records.

The language folder is the client's language. The home country decides the invoice rules. Every invoice opens with
"Draft for accountant review. Not tax or accounting advice."; reminders 1 and 2 with "Draft. Not sent."; reminder 3
with "Draft for review. Not legal advice." No agent sends an invoice or a reminder: the person does, from their own
mail. An adviser (a Steuerberater or a gestor) checks each template before its first use, and a native speaker reads
the German and Spanish wording.
