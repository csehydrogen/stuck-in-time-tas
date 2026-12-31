"""Single-loop castle and third-ending planner. Offline simulation only.

Reuses tas_late.Journey for travel rules, fights, XP, items and checkpoints.
No live save, screen or keyboard access. Every ordinary route is built from a
snapshot supplied by the caller. The projection deliberately uses the bottom
of the 14..26 familiarity range. Predictions are not observed game outcomes.
"""
from __future__ import annotations

import heapq
import math
import tas_city as city
import tas_late as late
from tas_late import ALT, CH, FIRE, KING, NEC, Budget, level, has_crystals


def prefix(a):
    """An optional city approach with enough capacity for both altar crossings."""
    default = city.castle_prefix(a)
    if not default.get("ready"):
        return default
    rank = int(a["SkillsData"]["Skills"]["ManaKill"]["Lvl"])
    if rank < 2 or default.get("trial_kills", 0) < 3:
        return default

    def can_grow(z):
        if not z.get("ready") or z.get("trial_kills", 0) < 5:
            return False
        try:
            FastJourney(a, z).grow(260, 235, 473)
            return True
        except Budget:
            return False

    if default["spirit"] >= 6 and default.get("trial_kills", 0) >= 10 and can_grow(default):
        return default
    # For a small mana refund, compare early approaches instead of ranking
    # solely by the number of consecutive fights possible on first arrival.
    if rank == 2:
        v = city.parse(a)
        coeff = 20000 / (1 + v.lv(CH, "T")/20)**.8
        for attempt in city._attempts(v):
            if attempt.failed:
                continue
            for additional in (0, 1):
                arrival = attempt.copy().go("T"*additional)
                if arrival.failed:
                    break
                run = city._post(arrival, None, False, False, 0)
                if run.failed or run.shield < 7:
                    continue
                cost = coeff/run.atk()
                if cost > 370 or run.bank()+7*(360-cost) < 1760:
                    continue
                z = city._report(run)
                if can_grow(z):
                    return z
    # Extra Spirit can trade a few first-round kills for a viable round trip.
    for s in (10, 8, 6):
        z = city.castle_prefix(a, spirit=s)
        if can_grow(z):
            return z
    return default


def typing_seconds(old, new, period=.020):
    """Game.enter timing, including grouped backspace and Shift release waits."""
    from tas_io import changes
    steps = changes(old, new)
    if not steps:
        return 0.
    units = len(steps) + 1
    for (k, ten), (nxt, nt) in zip(steps, steps[1:]):
        units += int(k == nxt or k == "BACK" or ten != nt)
        units += int(ten and not nt)
    return round(period * units, 3)


class FastJourney(late.Journey):
    def __init__(self, a, z):
        super().__init__(a, z, roll=14)
        self.paths = {}
        self.refills = 0
        self.shopping = 0
        self.first_portal = False
        self.farm_safe = False

    def _trunk(self, dest):
        """Dijkstra over straight runs up to 10 steps.

        Single-step shortest paths incur repeated-key delays. Ten steps take
        one Shift+direction input. The graph still charges every walked tile.
        Both tile familiarity and cleared obstacles improve on the way back.
        """
        start = self.p
        dist, prev, cache = {start: 0}, {}, {}
        q = [(0, start)]
        portals = level(self.f(city.SEWER, "I")) >= 20
        holes = {city.MINE: city.SEWER, city.SEWER: city.MINE}

        def cost(p):
            if p in cache:
                return cache[p]
            e = late.t.elements[p]
            fight = e in late.BLOCK and p not in self.defeated
            walk = late.t.crossing(p, self.boots, self.research, fight or p in self.defeated)
            if walk >= 100000:
                return math.inf
            base = self.predict(p, "C", walk)
            if fight:
                base += self.predict(p, "F", late.BLOCK[e][0])
            cache[p] = math.ceil(base / self.speed()) + .006 * base + 2 * fight
            return cache[p]

        while q:
            g, p = heapq.heappop(q)
            if dist[p] < g:
                continue
            if p == dest:
                break
            if p in holes and portals:
                u = holes[p]
                n = g + math.ceil(self.predict(p, "I", 800) / self.speed()) + 6
                if dist.get(u, math.inf) > n:
                    prev[u] = p, "E", 1
                    dist[u] = n
                    heapq.heappush(q, (n, u))
            for k, (dx, dy) in late.dirs.items():
                v, score = p, g
                for count in range(1, 11):
                    u = (v[0] + dx, v[1] + dy)
                    if late.t.entry_blocked(u, self.passages):
                        break
                    score += cost(v)
                    if not math.isfinite(score):
                        break
                    total = score + (count if count < 10 else 2) * 2.2 + 1.8
                    if total < dist.get(u, math.inf):
                        prev[u] = p, k, count
                        dist[u] = total
                        heapq.heappush(q, (total, u))
                    v = u
        if dest not in prev:
            raise Budget("no swamp crossing")
        steps, p = [], dest
        while p != start:
            earlier, k, count = prev[p]
            if k == "E":
                steps.append((k, p))
            else:
                dx, dy = late.dirs[k]
                for i in range(count):
                    steps.append((k, (p[0] - dx*i, p[1] - dy*i)))
            p = earlier
        return steps[::-1]

    def travel(self, dest):
        if (self.p, dest) not in ((NEC, CH), (CH, NEC)):
            return super().travel(dest)
        key = self.p, dest
        if key not in self.paths:
            self.paths[key] = self._trunk(dest)
        for k, u in self.paths[key]:
            p = self.p
            e = late.t.elements[p]
            if e in late.BLOCK and p not in self.defeated:
                self.act("T", *late.BLOCK[e])
                self.defeated.add(p)
            cost = 800 if k == "E" else late.t.crossing(p, self.boots, self.research, p in self.defeated)
            self.act(k, cost)
            self.p = u

    def grow(self, body, heart, spirit):
        """Increase speed early. Postpone large Spirit purchases until fights are cheap."""
        self.mark("Chancellor")
        for _ in range(85):
            if self.b >= body and self.s >= spirit and self.h >= heart:
                break
            remain = body + heart + spirit - self.b - self.h - self.s
            if self.sk("ManaKill") < 1:
                raise Budget("no mana refund")
            target = min(remain, max(25, int(self.mx() / 34)))
            # A weak rank-2 start sometimes needs another two fights to fund
            # both crossings. Restrict the smaller buffer to low attack costs.
            min_hp = 5
            if (self.sk("ManaKill") == 2 and level(self.base(CH, "F")) < 38
                    and self.b >= 33 and self.predict(CH,"F",20000) < 274):
                min_hp = 2.6
            while (self.hp > min_hp or self.heals) and self.available() < target:
                self.ch()
                if self.nch > 20000:
                    raise Budget("growth cap")
            if self.available() < 1:
                raise Budget("insufficient points")
            before = self.bank()
            self.travel(ALT)
            cost = max(100, before - self.bank())
            while self.available() > 0:
                if self.b < 33:
                    key = "T"
                elif self.s < 10:
                    key = "E"
                elif self.h < 5:
                    key = "R"
                elif self.hp < self.maxhp-2:
                    key = "T"
                elif self.s < 14 and self.h >= 15:
                    key = "E"
                elif self.h < min(heart, self.b*1.25):
                    key = "R"
                elif self.s < min(spirit, self.b*.18) and self.b > 140:
                    key = "E"
                elif self.b < body:
                    key = "T"
                elif self.h < heart:
                    key = "R"
                elif self.s < spirit:
                    key = "E"
                else:
                    break
                own = self.predict(ALT, {"T": "F", "R": "S", "E": "I"}[key], 75)
                reserve = cost + min(450, self.predict(CH, "F", 20000)) + 35
                if self.bank() < reserve + own:
                    if self.b < body and self.bank() > cost+120:
                        key = "T"
                    else:
                        break
                self.point(key)
            self.travel(CH)
            self.trips += 1
            if self.b >= body and self.s >= spirit and self.h >= heart:
                break
            while self.m < min(self.mx()*.96, 6000) and self.hp > 6:
                self.ch()
                if self.nch > 20000:
                    raise Budget("weak mana refund")
        if self.s < spirit or self.b < body or self.h < heart:
            raise Budget("growth incomplete")
        self.farm_safe = self.predict(CH, "F", 20000) < self.speed()
        if not self.farm_safe:
            raise Budget("unsafe late refill")
        self.refill()
        self.mark("Equipped")

    def shop(self, purchased):
        """Only the first Assassin kill pays XP, but subsequent hits still pay 10 gold."""
        count = max(0, 5-purchased)
        if count or not self.boots:
            self.travel(city.ASSASSIN)
            # Budget at list price, ignoring possible merchant discounts.
            cost = 12*count + (0 if self.boots else 15)
            for _ in range(max(0, math.ceil((cost-int(self.z.get("gold", 0)))/10))):
                self.act("T", 15000, 1.3)
            if not self.boots:
                self.travel(city.BOOTS)
                self.act("E", 250)
                self.boots = True
            if count:
                self.travel(city.LIFE)
                for _ in range(count):
                    self.act("E", 250)
                    self.heals += 1
                self.shopping = count
            self.travel(CH)
            self.refill()
        self.mark("Health potions")

    def train_speech(self):
        """Fit as many conversations as possible per visit, starting from observed S XP."""
        if level(self.f(NEC, "S")) >= 70:
            return
        self.mark("Necromancer")
        while level(self.f(NEC, "S")) < 70:
            before = self.m
            self.travel(NEC)
            reserve = max(10000, (before-self.m)*1.16+1000)
            initial = self.chats
            while self.m > reserve and level(self.f(NEC, "S")) < 70:
                self.act("R", 300)
                self.chats += 1
            if initial == self.chats or self.chats > 8500:
                raise Budget("insufficient speech budget")
            self.travel(CH)
            self.refill()
            self.refills += 1
        self.mark("Speech trained")

    def finish(self):
        """Use the opened stream now. The dead Necromancer still accepts wine.

        Installed reward scripts 1053..1055 grant the item after a fight at
        speech 70. Script 761 activates the passage and slug immediately. The
        bonfire checks the slug, Found Love and the king flag (140 and 1082).
        """
        if not (self.fuse or has_crystals(self.a)):
            raise Budget("closed passage")
        if level(self.f(NEC, "S")) < 70:
            raise Budget("insufficient speech")
        self.mark("Time slug")
        if not self.fuse:
            self.refill()
        for target, cost in [((14, 28), 350), ((45, 10), 300), ((47, 7), 200), (CH, 2500)]:
            self.travel(target)
            self.act("E", cost)
            if target == (47, 7):
                self.passages.update(("SecretPassageLeft", "SecretPassageRight"))
        self.passages.add("KingDoor")
        self.mark("Found Love")
        # Low health here is safe only when the Chancellor no longer strikes.
        for _ in range(1400):
            if self.available() >= math.ceil((self.maxhp-self.hp)/2) and self.m >= self.mx()*.985:
                break
            if self.predict(CH, "F", 20000) >= self.speed():
                raise Budget("unsafe refill after mountain")
            self.ch()
        else:
            raise Budget("missing king reserve")
        if self.hp < self.maxhp-1:
            self.travel(ALT)
            while self.available() > 0 and self.hp < self.maxhp-1:
                self.point("T")
        self.travel((55, 66))
        self.act("E", 150)
        self.travel(NEC)
        self.act("R", 15000)  # the wine dialogue differs from ordinary speech
        self.love = True
        self.passages.add("KingDemon")
        self.mark("King")
        self.travel(KING)
        self.act("T", 100000, 3, rate=53.33)
        self.defeated.add(KING)
        self.mark("Bonfire")
        self.travel(FIRE)
        self.act("E", 5000)
        self.mark("Ending 3")


def _purchases(a, z):
    simulated = city._simulate(a, z["keys"])
    if simulated.failed or simulated.pos != CH:
        raise Budget("could not validate city prefix")
    return int(simulated.used[city.LIFE, "E"])


def choose(a, pre=None, diagnostic=False):
    if pre is None:
        pre = prefix(a)
    if not pre.get("ready") or tuple(pre["pos"]) != CH:
        raise Budget("city prefix not ready")
    purchased = _purchases(a, pre)
    best = None
    # Each profile is (Body, Heart, Spirit, minimum research with four potions).
    profiles = [(260,235,473,560), (285,215,500,655), (315,177,530,785)]
    if has_crystals(a):
        profiles = [(260,170,468,0), (295,155,500,250), (335,150,540,475)]
    for b,h,s,books in profiles:
        j = FastJourney(a,pre)
        try:
            j.grow(b,h,s)
            j.shop(purchased)
            j.train_speech()
            target = min(1875, books + max(0,4-j.heals)*465)
            if j.research < target:
                j.maps(target)
            if not has_crystals(a):
                j.crystals()
                j.first_portal = True
            j.finish()
            if j.p != FIRE or KING not in j.defeated or not j.love or j.hp <= 0 or j.m <= 0:
                raise Budget("incomplete ending")
            plan = j.result("Ending 3", "Train speech, close the portal, recover the slug, bring wine, defeat the king and burn the slug", True)
            if diagnostic:
                plan["_projection"] = j
            if j.hp+j.heals*10 >= 8 and j.m >= 2500:
                return plan
            if best is None or j.hp > best["hp"]:
                best = plan
        except Budget:
            if j.stage == "Chancellor" and j.trips < 4:
                break
    if best is not None and best["hp"] >= 3 and best["mana"] >= 1500:
        return best
    # Keep the established practice planner for a prefix not yet strong enough.
    plan = late.choose(a,pre,diagnostic=diagnostic)
    if plan["hp"] > 0 and plan["mana"] > 0:
        return plan
    # If its last hit would have ended the run, retain only the completed hits.
    j = FastJourney(a,pre)
    for _ in range(min(100,plan["chancellor"])):
        try:
            j.ch()
        except Budget:
            break
    if not j.nch:
        raise Budget("no sustainable Chancellor fight")
    count = j.nch
    j = FastJourney(a,pre)
    for _ in range(count):
        j.ch()
    plan = j.result("Castle practice","Train completed Chancellor fights before extending the route")
    if diagnostic:
        plan["_projection"] = j
    return plan


def audit(index=876, label="def", mana_kill=None):
    """Read and simulate only the synthetic fixture, never a live save."""
    from tas_chain_test import load_checkpoint
    from tas_io import changes, apply_fake
    from time import perf_counter
    a = load_checkpoint(index,label)
    if mana_kill is not None:
        a["SkillsData"]["Skills"]["ManaKill"]["Lvl"] = mana_kill
    started = perf_counter()
    pre = prefix(a)
    plan = choose(a,pre,diagnostic=True)
    elapsed = perf_counter()-started
    keys = plan["keys"]
    steps = changes("",keys)
    assert keys.startswith(pre["keys"]) and apply_fake("",steps)==keys
    j = plan["_projection"]
    if plan.get("final"):
        assert j.love and KING in j.defeated and j.p==FIRE and keys.endswith("E")
        assert j.fuse or has_crystals(a)
        assert level(j.f(NEC,"S"))>=70 and j.hp>0 and j.m>0
        assert j.checkpoints[-1]["name"]=="Ending 3"
        if j.fuse:
            assert {late.QUEEN,NEC,city.CAPORAL,city.SAMURAI} <= j.bosses
    typing = typing_seconds("",keys)
    return dict(fixture=label, index=index, mana_kill=j.sk("ManaKill"),
                action=plan["action"],final=plan["final"],trial_kills=pre["trial_kills"],
                seconds=plan["seconds"],typing=typing,total=round(plan["seconds"]+typing,2),
                planning=round(elapsed,3),steps=len(keys),taps=len(steps),
                kills=j.nch,conversations=j.chats,books=j.research,
                hp=plan["hp"],health_potions=j.heals,mana=plan["mana"],
                checkpoints=plan["checkpoints"])


if __name__=="__main__":
    import argparse
    import json
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--label",default="def")
    cli.add_argument("--index",type=int,default=876)
    cli.add_argument("--mana-kill",type=int,choices=range(2,6))
    args=cli.parse_args()
    print(json.dumps(audit(args.index,args.label,args.mana_kill),indent=2))
