import {isIP} from 'node:net';
import {SafeFetchError} from './errors.js';
import {addressAllowed} from './policy.js';
import type {UrlPolicy, ValidatedUrl} from './policy.js';

export interface ResolverAnswer {
  readonly address: string;
  readonly family: number;
}

export type AddressResolver = (absoluteName: string) => Promise<readonly ResolverAnswer[]>;

export async function resolvePeers(
  target: ValidatedUrl,
  policy: UrlPolicy,
  lookup: AddressResolver,
): Promise<string[]> {
  if (target.hostKind !== 'dns') return [target.hostname];

  let answers: readonly ResolverAnswer[];
  try {
    answers = await lookup(`${target.hostname}.`);
  } catch {
    throw new SafeFetchError('DNS');
  }
  if (!Array.isArray(answers) || answers.length === 0) throw new SafeFetchError('DNS');

  const peers: string[] = [];
  let containsDeniedAddress = false;
  for (const answer of answers) {
    if (!answer || typeof answer.address !== 'string' ||
        (answer.family !== 4 && answer.family !== 6) ||
        answer.address.includes('%') || isIP(answer.address) !== answer.family) {
      throw new SafeFetchError('DNS');
    }

    if (addressAllowed(answer.address, policy)) {
      peers.push(answer.address);
    } else containsDeniedAddress = true;
  }

  if (containsDeniedAddress && policy.mixedDnsAnswers !== 'filter') {
    throw new SafeFetchError('ADDRESS');
  }
  const uniquePeers = [...new Set(peers)];
  if (uniquePeers.length === 0) throw new SafeFetchError('ADDRESS');
  return uniquePeers;
}
