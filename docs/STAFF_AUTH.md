# Staff sign-in

This change protects the ticket dashboard and every ticket API endpoint. Customer chat remains available without a staff account. Order ID and checkout email are still verified in code. Keep Vercel Deployment Protection enabled.

1. From the dedicated Supabase project's Connect dialog, set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` on the Vercel backend. Use the project URL and the current publishable key. No service role is required.
2. In Supabase Authentication, create or identify a staff user whose email is confirmed. Verify the person and copy their user ID. There is no public staff sign-up.
3. Use the Supabase SQL editor as a project administrator to grant staff access to that specific ID. Replace the example UUID, check that one intended ID is returned, and keep the password private.

```sql
update auth.users
set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb)
                        || '{"shopassist_admin": true}'::jsonb
where id = '00000000-0000-0000-0000-000000000000'::uuid
  and email_confirmed_at is not null and is_anonymous is false
returning id;
```

4. Deploy Preview with the two settings. Check that a signed-out visit to `/admin` opens the sign-in form. A customer account must be denied. Sign in with the authorised staff account, load a ticket, and sign out. Keep Production unchanged until staff access is verified and the deployment is approved.
5. To revoke access, remove `shopassist_admin` from that user's app metadata and revoke active sessions. Every protected request checks the user with Supabase Auth. User-editable metadata cannot grant staff access.

The backend keeps the access token in an HttpOnly, Secure, SameSite=Strict cookie for up to one hour. It does not store a refresh token. Staff sign in again after expiry. Sign-out clears the cookie and asks Supabase to revoke that session. Previously issued access tokens may be valid until expiry.

For offline local development with both Supabase settings unset, the existing `ADMIN_TOKEN` flow remains available. This fallback is disabled on Vercel. Do not deploy the staff change before a staff user and the matching environment settings are ready.
