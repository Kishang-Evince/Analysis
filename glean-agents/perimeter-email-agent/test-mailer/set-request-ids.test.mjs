import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseIds } from './set-request-ids.mjs';

test('parseIds reads subject and id from pasted table lines and skips the rest', () => {
  const text = [
    'Subject\tinternetMessageId',
    'Sign-off request [E17-03]\t<DM8PR16MB43912EA8@DM8PR16MB4391.namprd16.prod.outlook.com>',
    '| Workshop agenda [E17-04] | <DM8PR16MB4391E85B@DM8PR16MB4391.namprd16.prod.outlook.com> |',
    'Re: Delivery confirmation request [E19-01] <AB@x.outlook.com>',
    'Would you like sentDateTime included in the table?',
  ].join('\n');
  assert.deepEqual(parseIds(text), {
    'Sign-off request [E17-03]': 'DM8PR16MB43912EA8@DM8PR16MB4391.namprd16.prod.outlook.com',
    'Workshop agenda [E17-04]': 'DM8PR16MB4391E85B@DM8PR16MB4391.namprd16.prod.outlook.com',
    'Delivery confirmation request [E19-01]': 'AB@x.outlook.com',
  });
});
