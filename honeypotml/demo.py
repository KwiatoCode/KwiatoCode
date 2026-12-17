"""Offline smoke test on synthetic HTTP records. No network or log files."""
from honeypotml.httpmodel.preprocessing import Fields, canonical
from honeypotml.httpmodel.modeling import assemble, estimators, text_features


def main():
    sample = Fields("GET", b"/courses", b"token=synthetic-value&page=1")
    assert "synthetic-value" not in canonical(sample)
    assert "[redacted]" in canonical(sample)
    rows = [Fields("GET", path) for path in
            (b"/courses", b"/courses/math", b"/demo", b"/demo/example")]
    model = assemble(text_features(), estimators()["logistic_regression"])
    model.fit(rows, [0, 0, 1, 1])
    predictions = model.predict([sample, Fields("GET", b"/demo/test")])
    assert predictions.shape == (2,)
    print("Redaction OK. Synthetic route groups:", predictions.tolist())


if __name__ == "__main__":
    main()

