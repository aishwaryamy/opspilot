insert into orgs (id, name)
values ('11111111-1111-1111-1111-111111111111', 'Demo Org')
on conflict do nothing;

insert into users (id, email, name)
values ('22222222-2222-2222-2222-222222222222', 'demo@example.com', 'Demo User')
on conflict do nothing;

insert into memberships (org_id, user_id, role)
values (
  '11111111-1111-1111-1111-111111111111',
  '22222222-2222-2222-2222-222222222222',
  'owner'
)
on conflict do nothing;

insert into conversations (id, org_id, user_id, title)
values (
  '33333333-3333-3333-3333-333333333333',
  '11111111-1111-1111-1111-111111111111',
  '22222222-2222-2222-2222-222222222222',
  'Demo Conversation'
)
on conflict do nothing;
