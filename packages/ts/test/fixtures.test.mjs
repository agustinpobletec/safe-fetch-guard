import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { isIP } from "node:net";
import test from "node:test";
import { SafeFetchError } from "../dist/esm/errors.js";
import { runFetch } from "../dist/esm/fetch.js";
import { validateUrl } from "../dist/esm/policy.js";

const directory = new URL("../../../fixtures/evasion/",import.meta.url);
const cases = readdirSync(directory)
  .filter(name => name.endsWith(".json"))
  .sort()
  .flatMap(file => JSON.parse(readFileSync(new URL(file,directory),"utf8")));
const identifiers = new Set();

for (const item of cases) {
  assert.equal(identifiers.has(item.id),false,`duplicate fixture id: ${item.id}`);
  identifiers.add(item.id);
  assert.match(item.id,/^[a-z0-9]+(?:-[a-z0-9]+)*$/);
  assert.match(item.category,/^[a-z0-9]+(?:-[a-z0-9]+)*$/);
  assert.equal(typeof item.input,"string");
  assert.ok(item.input.length > 0);
  assert.equal(new URL(item.source).protocol,"https:");
  assert.ok(["pure","offline-transport"].includes(item.stage));
  assert.equal(item.policy,"default");
  assert.ok(["allow","deny"].includes(item.expected.decision));
  assert.deepEqual(
    Object.keys(item.expected).sort(),
    item.expected.decision === "deny" ? ["code","decision"] : ["decision"],
  );
  if (item.expected.decision === "deny") {
    assert.equal(typeof item.expected.code,"string");
    assert.ok(item.expected.code.length > 0);
  }
  if (item.stage === "offline-transport") assert.ok(item.scenario);
  if (item.scenario !== undefined) {
    assert.equal(item.stage,"offline-transport");
    assert.deepEqual(Object.keys(item.scenario).sort(),["resolverAnswers","responseStatus"]);
    assert.ok(Array.isArray(item.scenario.resolverAnswers));
    assert.ok(item.scenario.resolverAnswers.length > 0);
    for (const address of item.scenario.resolverAnswers) assert.ok(isIP(address));
    assert.ok(Number.isInteger(item.scenario.responseStatus));
    assert.ok(item.scenario.responseStatus >= 200 && item.scenario.responseStatus <= 599);
  }

  test(`${item.id}: validator and isolated transport`,async () => {
    let validatedTarget;
    let validation;
    try {
      validatedTarget = validateUrl(item.input,{});
      validation = {decision:"allow"};
    } catch (error) {
      if (!(error instanceof SafeFetchError)) throw error;
      validation = {decision:"deny",code:error.code};
    }
    const expectedValidation = item.stage === "pure"
      ? item.expected
      : {decision:"allow"};
    assert.deepEqual(validation,expectedValidation);

    const names = [];
    const requests = [];
    const answers = item.scenario?.resolverAnswers ?? ["8.8.8.8"];
    const status = item.scenario?.responseStatus ?? 200;
    const pending = runFetch(item.input,{},{
      lookup:async name => {
        names.push(name);
        return answers.map(address => ({address,family:isIP(address)}));
      },
      request:async (_url,peer) => {
        requests.push({href:_url.href,peer});
        return {response:new Response("offline fixture response",{status})};
      },
    });
    let transport;
    try {
      const response = await pending;
      transport = {decision:"allow",status:response.status};
    } catch (error) {
      if (!(error instanceof SafeFetchError)) throw error;
      transport = {decision:"deny",code:error.code};
    }
    const expectedTransport = item.expected.decision === "allow"
      ? {decision:"allow",status}
      : item.expected;
    assert.deepEqual(transport,expectedTransport);

    if (item.stage === "pure" && item.expected.decision === "deny") {
      assert.deepEqual([names,requests],[[],[]]);
    } else {
      const expectedName = validatedTarget.hostKind === "dns"
        ? `${validatedTarget.hostname}.`
        : null;
      const expectedPeers = item.expected.decision === "deny"
        ? []
        : expectedName === null
          ? [validatedTarget.hostname]
          : [...new Set(answers)];
      assert.deepEqual(names,expectedName === null ? [] : [expectedName]);
      assert.deepEqual(requests,expectedPeers.map(peer => ({href:validatedTarget.href,peer})));
    }
  });
}
