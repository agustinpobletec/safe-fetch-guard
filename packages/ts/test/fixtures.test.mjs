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
  assert.match(item.source,/^https:\/\//);
  assert.ok(["pure","offline-transport"].includes(item.stage));
  assert.equal(item.policy,"default");
  assert.ok(["allow","deny"].includes(item.expected.decision));
  if (item.expected.decision === "deny") assert.equal(typeof item.expected.code,"string");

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
