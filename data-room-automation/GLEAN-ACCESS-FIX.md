# Glean shows "No access" on the synced SharePoint files

Date: 29 Dec 2026. Test setup only.

## Problem

You and Dharmesh can open the folder in SharePoint, including with the Perimeter account. Glean's Access verification shows **No access** on files in it, so search and the Data Room Assistant agent cannot read them.

- SharePoint: Evince tenant (`evincedevelopment.sharepoint.com`), crawled by the `ED-Share` connector.
- Glean: Perimeter's instance.
- Folder: `https://evincedevelopment.sharepoint.com/sites/PerimeterHealthcare/Shared%20Documents/Glean%20Ideals`

## Likely cause (not confirmed)

```mermaid
flowchart LR
    subgraph Evince["Evince tenant: SharePoint"]
        F[Glean Ideals folder] --> G[Guest record for your Perimeter email]
    end
    subgraph Perimeter["Perimeter: Glean"]
        L[Your Perimeter login] --> U[Glean user record]
    end
    G -. "not linked" .-> U
    U --> R[No access]
```

SharePoint knows you as a guest. Glean may not connect that guest record to your Glean user, so it cannot apply the folder permission to you.

## Step 1: result so far

Reported on 29 Dec 2026: you and Dharmesh also have **No access** on files in the `General` folder of the same site.

So the problem is not the `Glean Ideals` folder, its share, or a rename. It affects the whole site for Perimeter users. The likely cause is the identity link, or permission mapping on the `ED-Share` connector. Do steps 2, 3 and 4.

## Step 2: check the SharePoint side (Evince admin)

1. On one failing file, open **Manage access**. Note the exact users or groups listed, and confirm you and Dharmesh are among them.
2. In Entra admin center, then Users, open the guest record for each of you. Note `mail`, `userPrincipalName` and `proxyAddresses`.
3. Compare the tenant ID of `evincedevelopment.sharepoint.com` with the tenant ID used by the `ED-Share` parent Microsoft 365 connection. If they differ, stop and ask the Glean admin before changing the connector.

Do not fix this by sharing with "Everyone" or a broad group.

## Step 3: link the identities (Perimeter identity and Glean admin)

1. Compare each Glean profile email and aliases with the values from step 2.
2. If the Evince-side address is missing, add it to `proxyAddresses` in Perimeter's identity provider. Glean picks it up on its next identity crawl.
3. If the identity provider cannot store it, ask Glean Support for a manual alias mapping.

## Step 4: recheck

1. Run Access verification on the same file for you and for Dharmesh.
2. Check one user who should not have access. They must still show No access.
3. If it still fails, send Glean Support: the `ED-Share` instance, the file URL, the affected users, the principals from step 2, and the check results.

## Production

Put the library in Perimeter's own SharePoint. Glean then matches users without the cross-tenant link. Delete the seller files from the Evince test site after testing.
