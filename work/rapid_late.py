"""An offline single-loop ending planner for Stuck in Time.

Use only an in-memory snapshot and simulated prefix. Costs assume no free
actions, no critical hits and minimum 14 familiarity gains for every step.
"""
import math
import fast_late as fast
from fast_late import ALT, CH, FIRE, KING, NEC, Budget, level, has_crystals, late

def prefix(a):
    return fast.prefix(a)


def _purchases(a, pre):
    """Accept the receipt from the caller's exact city replay when supplied."""
    if "_purchased_life" not in pre:
        return fast._purchases(a, pre)
    count = int(pre["_purchased_life"])
    if count != pre["_purchased_life"] or not 0 <= count <= 5:
        raise Budget("invalid life potion count")
    return count


class RapidJourney(fast.FastJourney):
    def grow(self, body, heart, spirit):
        """Increase speed early. Postpone large Spirit purchases until fights are cheap."""
        self.mark("Chancellor")
        for _ in range(85):
            if self.b >= body and self.s >= spirit and self.h >= heart:
                break
            remain = body + heart + spirit - self.b - self.h - self.s
            if self.sk("ManaKill") < 1:
                raise Budget("no mana refund")
            target = min(remain, max(25, int(self.mx() / 30)))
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
                if self.b < 30:
                    key = "T"
                elif self.s < 8:
                    key = "E"
                elif self.h < 12:
                    key = "R"
                elif self.hp < self.maxhp-2 and self.b < body:
                    key = "T"
                elif self.s < 14 and self.h >= 15:
                    key = "E"
                elif self.h < min(heart, self.b*1.4):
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
                reserve = cost + min(450, self.predict(CH, "F", 20000)) + (35 if self.b < 100 else 200)
                if self.bank() < reserve + own:
                    if self.b < body and self.bank() > (cost+120 if self.b < 90 else reserve+5):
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


    def train_speech(self):
        """Estimate the way back from the return route with all fights charged."""
        if level(self.f(NEC, "S")) >= 70:
            return
        self.mark("Necromancer")
        while level(self.f(NEC, "S")) < 70:
            self.travel(NEC)
            pair = NEC, CH
            if pair not in self.paths:
                self.paths[pair] = self._trunk(CH)
            pos, reserve = NEC, 900
            for k, nxt in self.paths[pair]:
                tile = late.t.elements[pos]
                fight = tile in late.BLOCK and pos not in self.defeated
                if fight:
                    reserve += self.predict(pos, "F", late.BLOCK[tile][0])
                if k == "E":
                    reserve += self.predict(pos, "I", 800)
                else:
                    cost = late.t.crossing(pos, self.boots, self.research, fight or pos in self.defeated)
                    reserve += self.predict(pos, "C", cost)
                pos = nxt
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


def choose(a, pre=None, diagnostic=False):
    if pre is None:
        pre = prefix(a)
    if not pre.get("ready") or tuple(pre["pos"]) != CH:
        raise Budget("city prefix not ready")
    purchased = _purchases(a, pre)
    best = None
    # Each profile is (Body, Heart, Spirit, minimum research with four potions).
    profiles = [(225,380,470,470), (232,360,495,560)]
    if has_crystals(a):
        profiles = [(260,170,468,0), (295,155,500,250), (335,150,540,475)]
    for cls, (b,h,s,books) in ([(RapidJourney,p) for p in profiles] + [
            (fast.FastJourney,p) for p in ((260,235,473,560), (285,215,500,655), (315,177,530,785))]):
        j = cls(a,pre)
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
            if cls == fast.FastJourney and j.stage == "Chancellor" and j.trips < 4:
                break
    if best is not None and best["hp"] >= 3 and best["mana"] >= 1500:
        return best
    # Keep the established practice planner for a prefix not yet strong enough.
    plan = late.choose(a,pre,diagnostic=diagnostic)
    if plan["hp"] > 0 and plan["mana"] > 0:
        return plan
    # If its last hit would have ended the run, retain only the completed hits.
    j = fast.FastJourney(a,pre)
    for _ in range(min(100,plan["chancellor"])):
        try:
            j.ch()
        except Budget:
            break
    if not j.nch:
        raise Budget("no sustainable Chancellor fight")
    count = j.nch
    j = fast.FastJourney(a,pre)
    for _ in range(count):
        j.ch()
    plan = j.result("Castle practice","Train completed Chancellor fights before extending the route")
    if diagnostic:
        plan["_projection"] = j
    return plan
