"""The tool table. The safety rules live here so they hold whatever a skill asks."""
from .graph import q

CATEGORY = 'Brief: Ignored'
MAX_BODY = 200_000


def _id(value, what='messageId'):
    if not isinstance(value, str) or not value.strip() or len(value) > 1024:
        raise ValueError(f'{what} must be a non-empty string')
    return value


def _body(html):
    if not isinstance(html, str) or not html.strip():
        raise ValueError('bodyHtml must be a non-empty string')
    if len(html.encode('utf-8')) > MAX_BODY:
        raise ValueError('bodyHtml is over 200 KB')
    return {'body': {'contentType': 'HTML', 'content': html}}


def _categories(g, message_id):
    got = g.request('GET', f'/me/messages/{q(message_id)}?$select=categories')
    return list(got.get('categories') or [])


def set_category(g, message_id):
    message_id = _id(message_id)
    cats = _categories(g, message_id)
    if CATEGORY in cats:
        return {'changed': False, 'categories': cats}
    cats.append(CATEGORY)
    g.request('PATCH', f'/me/messages/{q(message_id)}', {'categories': cats})
    return {'changed': True, 'categories': cats}


def clear_category(g, message_id):
    message_id = _id(message_id)
    cats = _categories(g, message_id)
    if CATEGORY not in cats:
        return {'changed': False, 'categories': cats}
    cats = [c for c in cats if c != CATEGORY]
    g.request('PATCH', f'/me/messages/{q(message_id)}', {'categories': cats})
    return {'changed': True, 'categories': cats}


def create_reply_draft(g, message_id, body_html):
    message_id = _id(message_id)
    body = _body(body_html)
    draft = g.request('POST', f'/me/messages/{q(message_id)}/createReply', {})
    draft_id = draft['id']
    g.request('PATCH', f'/me/messages/{q(draft_id)}', body)
    return {'draftId': draft_id, 'webLink': draft.get('webLink')}


def update_draft(g, draft_id, body_html):
    draft_id = _id(draft_id, 'draftId')
    body = _body(body_html)
    if not g.request('GET', f'/me/messages/{q(draft_id)}?$select=isDraft').get('isDraft'):
        raise ValueError('That message is not a draft. Only drafts can be updated.')
    g.request('PATCH', f'/me/messages/{q(draft_id)}', body)
    return {'draftId': draft_id, 'updated': True}


def _schema(**props):
    return {'type': 'object', 'properties': {k: {'type': 'string', 'description': d} for k, d in props.items()},
            'required': list(props), 'additionalProperties': False}


def build_tools(g, cfg):
    return {
        'brief_set_category': {
            'description': f'Add the "{CATEGORY}" category to one message. Other categories are kept.',
            'schema': _schema(messageId='Graph message id'), 'write': True,
            'fn': lambda a: set_category(g, a.get('messageId'))},
        'brief_clear_category': {
            'description': f'Remove the "{CATEGORY}" category from one message. Other categories are kept.',
            'schema': _schema(messageId='Graph message id'), 'write': True,
            'fn': lambda a: clear_category(g, a.get('messageId'))},
        'brief_create_reply_draft': {
            'description': 'Create a reply draft to one message with the given HTML body. Never sends it.',
            'schema': _schema(messageId='Graph message id', bodyHtml='Reply body as HTML'), 'write': True,
            'fn': lambda a: create_reply_draft(g, a.get('messageId'), a.get('bodyHtml'))},
        'brief_update_draft': {
            'description': 'Replace the body of an existing draft. Refuses anything that is not a draft.',
            'schema': _schema(draftId='Graph id of the draft', bodyHtml='New body as HTML'), 'write': True,
            'fn': lambda a: update_draft(g, a.get('draftId'), a.get('bodyHtml'))},
    }
