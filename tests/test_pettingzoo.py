"""Test 13: PettingZoo parallel API compliance (+ wrapper semantics)."""
import numpy as np
import pytest

pz_test = pytest.importorskip("pettingzoo.test", reason="pettingzoo not installed")

from environment.pettingzoo_env import MavryxParallelEnv, targets_to_orders  # noqa: E402
from environment.policy import VehicleStatus  # noqa: E402


def test_parallel_api_compliance():
    pz_test.parallel_api_test(MavryxParallelEnv(), num_cycles=1000)


def test_spaces_and_episode_lifecycle():
    env = MavryxParallelEnv()
    assert len(env.possible_agents) == 8
    obs, infos = env.reset(seed=1)
    a0 = env.possible_agents[0]
    assert env.observation_space(a0).shape == (6,) and env.action_space(a0).n == 21
    assert all(env.observation_space(a).contains(o) for a, o in obs.items())
    steps = 0
    while env.agents:
        acts = {a: env.action_space(a).sample() for a in env.agents}
        obs, rew, term, trunc, infos = env.step(acts)
        steps += 1
        assert not any(term.values())
    assert steps == env.horizon and all(trunc.values())
    assert obs[a0][5] == pytest.approx(1.0)


def test_seeded_determinism():
    def rollout(seed):
        env = MavryxParallelEnv()
        obs, _ = env.reset(seed=seed)
        out = [np.stack([obs[a] for a in env.possible_agents])]
        rng = np.random.default_rng(0)
        while env.agents:
            acts = {a: int(rng.integers(0, 21)) for a in env.agents}
            obs, *_ = env.step(acts)
            out.append(np.stack([obs[a] for a in env.possible_agents]))
        return np.stack(out)
    assert np.array_equal(rollout(4), rollout(4))
    assert not np.array_equal(rollout(4), rollout(5))


def test_targets_to_orders_moves_only_available_to_deficit_zones():
    env = MavryxParallelEnv()
    env.reset(seed=0)
    o = env.sim.observation()
    targets = np.zeros(8)
    targets[7] = 20                                 # everyone wants to be in zone H
    orders = targets_to_orders(targets, o.vehicles, env.sim.config.travel, 20)
    moved = {vo.vehicle_id for vo in orders}
    avail = {v.vehicle_id for v in o.vehicles if v.status is VehicleStatus.AVAILABLE}
    assert moved <= avail and all(vo.target_zone == 7 for vo in orders)
    # deterministic
    assert orders == targets_to_orders(targets, o.vehicles, env.sim.config.travel, 20)
    # targets equal to the current layout -> no orders
    cur = np.zeros(8)
    for v in o.vehicles:
        cur[v.zone] += 1
    assert targets_to_orders(cur, o.vehicles, env.sim.config.travel, 20) == []
