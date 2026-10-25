# Tests worth keeping

## What a good test looks like

It drives the code the way a caller does and checks what the caller can see.

```python
# Good: public functions only, and an outcome the caller cares about
def test_paid_invoice_is_settled():
    invoice = create_invoice(amount=120)
    record_payment(invoice.id, amount=120)
    assert get_invoice(invoice.id).status == "settled"
```

Such a test:

- uses only the public interface
- names a behaviour, not a mechanism
- keeps passing when the inside is rewritten
- checks one outcome

## Warning signs

A test is tied to the implementation when it:

- fakes a class you own
- calls a private function
- counts calls or checks their order
- fails after a refactor that changed no behaviour
- has a name that says how instead of what
- reaches around the interface to look at the result

```python
# Weak: fails if billing stops posting to the ledger this way, even when the result is right
def test_record_payment_posts_to_ledger(mocker):
    post = mocker.patch("billing.ledger.post")
    record_payment(invoice_id=7, amount=120)
    post.assert_called_once_with(7, 120)

# Weak: inspects a table instead of the function that reads it back
def test_create_invoice_inserts_row(db):
    create_invoice(amount=120)
    assert db.execute("SELECT count(*) FROM invoices").scalar() == 1

# Better: reads the result back through the same interface
def test_created_invoice_can_be_fetched():
    invoice = create_invoice(amount=120)
    assert get_invoice(invoice.id).amount == 120
```

## Tests that cannot fail

When the expected value is worked out the same way the code works it out, the test
agrees with any bug. Write the expected value as a literal you computed by hand.

```python
# Cannot fail: repeats the code's own arithmetic
def test_invoice_total():
    lines = [Line(price=30, qty=2), Line(price=15, qty=1)]
    assert invoice_total(lines) == sum(l.price * l.qty for l in lines)

# Can fail: 30 x 2 + 15, worked out once by hand
def test_invoice_total():
    assert invoice_total([Line(price=30, qty=2), Line(price=15, qty=1)]) == 75
```
