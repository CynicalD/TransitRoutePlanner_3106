"""The Bayesian part: how often each kind of morning happens, how often an alert shows up on each, and today's posterior."""
from dataclasses import dataclass


@dataclass
class Model:
    prior: dict     # kind -> P(kind)
    p_alert: dict   # kind -> P(alert | kind)
    mornings: dict  # kind -> the past mornings of that kind


def fit(mornings, alpha=1):
    """Count the prior and the alert likelihood from past mornings.

    alpha is add-one (Laplace) smoothing: with few mornings, an alert never seen on one kind of
    morning would otherwise get probability 0 and make that kind impossible. alpha=0 is plain counting.
    """
    by_kind = {}
    for m in mornings:
        by_kind.setdefault(m.kind, []).append(m)
    prior = {kind: len(ms) / len(mornings) for kind, ms in by_kind.items()}
    p_alert = {kind: (sum(m.alert for m in ms) + alpha) / (len(ms) + 2 * alpha) for kind, ms in by_kind.items()}
    return Model(prior, p_alert, by_kind)


def posterior(model, alert):
    """P(kind | today's evidence) by Bayes' rule. alert=None means no evidence, so the posterior is the prior."""
    if alert is None:
        return dict(model.prior)
    joint = {kind: p * (model.p_alert[kind] if alert else 1 - model.p_alert[kind])
             for kind, p in model.prior.items()}
    total = sum(joint.values())
    return {kind: p / total for kind, p in joint.items()}


def average_delays(mornings):
    """Mean minutes late per route over past mornings, for the average-delay baseline."""
    routes = mornings[0].delays
    return {route: sum(m.delays[route] for m in mornings) / len(mornings) for route in routes}
