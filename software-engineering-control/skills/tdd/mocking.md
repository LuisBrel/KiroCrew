# Fakes: where they belong

Swap a dependency for a fake only where your code meets something it does not own:

- a third-party service (a mail provider, a card processor, a maps API)
- the clock and random numbers
- a database, when a real test database is too slow or not available
- the file system, when a temporary folder will not do

Keep everything you own real. A test that fakes your own classes checks the wiring you
wrote, not the result a caller sees, and it breaks on every refactor.

## Shape the edge so a fake is easy

**Take the dependency as a parameter.** Code that builds its own client can only be
tested by patching.

```python
# Easy to fake: the mailer comes in from outside
def send_receipt(invoice, mailer):
    mailer.send(to=invoice.email, subject=f"Receipt {invoice.number}")

# Hard to fake: the mailer is built inside
def send_receipt(invoice):
    mailer = SmtpMailer(host=os.environ["SMTP_HOST"])
    mailer.send(to=invoice.email, subject=f"Receipt {invoice.number}")
```

**Give each outside call its own named method.** One catch-all `get(path, params)` makes
every fake branch on its arguments. One method per operation lets each fake return a
single fixed answer.

```python
# One method per operation: each fake returns one shape
class WeatherClient:
    def forecast(self, city): ...
    def alerts(self, region): ...

# One catch-all: the fake must read the path to know what to return
class WeatherClient:
    def get(self, path, params): ...
```

With named operations, test setup needs no `if`, each test shows which outside calls it
relies on, and a type checker can check every call on its own.
