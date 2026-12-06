"""Demonstration replay (Day 4B): record one seeded episode per policy, then render it.

Adding an A2 panel (hook for the main track)
--------------------------------------------
1. The A2 policy must be creatable with ``evaluation.suite.make_policy("A2")`` - i.e. registered with
   ``register_policy`` in some module.
2. If it is not a subclass of ``A1Policy``/``NominalPlannerPolicy``, register an adapter with
   ``review.adapters.register_adapter``.  Warnings returned by ``adapter.warnings(obs)`` appear in the
   "warning issued" lane and in the card summary without any change here.
3. Run::

       python -m replay.run --import <module that registers A2> \\
           --policies A0_none NominalPlanner A1_cd A2 Oracle --prefix day4b_replay_a2
"""
