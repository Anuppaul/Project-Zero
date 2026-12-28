# Owner-controlled production decision contract (not executed)

Before a managed deployment can even be considered:

1. Identify the actual target host, exact service, exact candidate identity,
   dependency/OS compatibility, and the maintenance window.
2. Obtain explicit separate owner authorization for that target and change.
   Historical permission to query OSV does not authorize deployment.
3. Verify actual backup coverage of service configuration, data, secrets
   handled by the owner, current executable and dependency state; record
   restoration proof in an isolated matching target.
4. Record maintenance/quiescence, access and independent acceptance criteria;
   define abort conditions and who may resume service.
5. If any item is missing, deny deployment. If an actual approved deployment
   fails, follow the target-specific restoration plan; revalidate the service
   before resuming it. Do not automatically reactivate vulnerable packages.

No real production operator has attested to these items. Physical desktop
receipts/accessibility, upstream release tag verification, CA administrative
authorization and managed/production gates remain open. The lab restores only
the updated candidate payload to a fresh disabled slot, not a production
service. Next: consolidate the outstanding owner gate/evidence matrix and
separate cloud-verifiable gaps from owner-only blockers.
