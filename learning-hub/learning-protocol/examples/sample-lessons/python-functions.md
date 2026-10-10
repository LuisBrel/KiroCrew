# Sample Programming Lesson — Python Functions

> Static demonstration only. Run the code and make the learner predict before execution.

## Goal

Write a function with a clear contract, test normal and boundary cases, and explain parameter/return behavior.

## Minimal example

```python
def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert a Celsius temperature to Fahrenheit."""
    return celsius * 9 / 5 + 32


assert celsius_to_fahrenheit(0) == 32
assert celsius_to_fahrenheit(100) == 212
```

## Line-by-line model

- `def` creates a named function.
- `celsius` is a parameter: a local name that receives an argument.
- `-> float` documents the intended return type.
- `return` sends one computed value back to the caller.
- The assertions are executable examples and regression checks.

## Prediction

Before running, predict the result of `celsius_to_fahrenheit(-40)` and explain each operation.

## Modify

Add a `fahrenheit_to_celsius` function and round-trip tests:

```python
for value in [-40.0, 0.0, 37.0, 100.0]:
    recovered = fahrenheit_to_celsius(celsius_to_fahrenheit(value))
    assert abs(recovered - value) < 1e-9
```

## Independent task

Write `mean(values: list[float]) -> float` with:

- correct behavior for positive and negative values
- a clear decision for an empty list
- tests for both cases
- an explanation of why the chosen error behavior is appropriate

## Project transfer

Use the function in a command-line temperature converter with input validation and tests.
