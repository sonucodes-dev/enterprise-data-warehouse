# NexusDW Continuous Deployment

Production website: https://nexusdw.pages.dev

## Execution sequence

1. Manually trigger NexusDW Warehouse Rebuild on main.
2. Provision temporary PostgreSQL infrastructure.
3. Reconstruct and validate the warehouse.
4. Generate approved analytical exports.
5. Upload validated public data as a workflow artifact.
6. Download the artifact into the frontend build job.
7. Restore locked npm dependencies.
8. Validate TypeScript and build the application.
9. Validate the production release.
10. Deploy static assets using Cloudflare Wrangler.
11. Check the production website response.

## Required GitHub Actions secrets

- CLOUDFLARE_API_TOKEN
- CLOUDFLARE_ACCOUNT_ID

The deployment token requires Cloudflare Pages Edit permission.
Credentials must never be committed to the repository.

## Security

Deployment is restricted to the main branch and requires a
successful warehouse job.

Only approved analytical datasets are included.
The local PostgreSQL database is not exposed publicly.

## Limitations

Deployment is manually triggered initially.
No permanent database server is required.
Browser SQL functionality requires separate runtime testing.
Hosting costs depend on free-tier allowances.
