# AWS account plan and credit gate

Load and execute this gate before every AWS write. Also load it before recommending AWS Organizations, AWS Control Tower, an account-plan upgrade, consolidated billing, or any action that can change Free Tier eligibility.

## Why this is blocking

A service having no additional service fee does not mean an action has no financial consequence. AWS states that when an account creates or joins an AWS Organization, or sets up an AWS Control Tower landing zone, Free Tier credits expire immediately, the account becomes ineligible to earn more Free Tier credits, and a Free Plan account is automatically upgraded to the Paid Plan.

This is a named failure mode: credits can become `0` while actual service spend remains `0`. Do not misdiagnose that result as resource consumption.

Authoritative sources, checked 2026-09-13:

- AWS Free Tier FAQs: https://aws.amazon.com/free/free-tier-faqs/
- Tracking AWS Free Tier usage: https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/tracking-free-tier-usage.html
- Applying AWS credits and contacting Support: https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/useconsolidatedbilling-credits.html

Refresh the current AWS documentation immediately before an Organizations, Control Tower, or account-plan change because eligibility and plan rules can change.

## Mandatory live read

Use the intended named profile. The account-plan API is available through the AWS CLI at no cost according to AWS Free Tier tracking documentation.

```bash
set -euo pipefail
AWS_PROFILE_NAME="${AWS_PROFILE_NAME:?set a named AWS profile}"
aws sts get-caller-identity \
  --profile "$AWS_PROFILE_NAME" \
  --query '{Account:Account,Arn:Arn}' \
  --output json \
  --no-cli-pager
aws freetier get-account-plan-state \
  --profile "$AWS_PROFILE_NAME" \
  --region us-east-1 \
  --query '{AccountId:accountId,PlanType:accountPlanType,PlanStatus:accountPlanStatus,RemainingCredits:accountPlanRemainingCredits}' \
  --output json \
  --no-cli-pager
```

Record the caller, account ID, plan type, plan status, remaining credit amount and unit, observation time, command status, and source URL in the pre-write evidence. Do not print credentials, session tokens, or SSO cache contents.

A denied, unsupported, malformed, stale, or missing response is `UNKNOWN`, never `PASS`. Stop the write until the financial effect can be established.

## Hard stop for plan-impacting actions

Before `CreateOrganization`, accepting an organization invitation, Control Tower landing-zone setup, or changing account plan:

1. Refresh the official documentation.
2. Run the mandatory live read.
3. Inspect the Billing console Credits page when exact expiration details are required.
4. If `PlanType` is `FREE`, credits are greater than zero, or either value is unknown, stop.
5. Tell the user: `This action will immediately expire the currently remaining USD X in Free Tier credits and automatically transition the account to the Paid Plan. Leaving or deleting the Organization is not documented as restoring those credits.`
6. Require a separate approval that explicitly acknowledges the exact amount at risk, immediate forfeiture, automatic Paid Plan transition, and possible non-reversibility. Approval for account setup, security hardening, Organizations itself, or a bundle of controls does not satisfy this gate.

Never use phrases such as `free`, `no cost`, or `no extra charge` for the overall change merely because the Organizations or Control Tower control-plane feature has no separate line-item fee.

## After a plan-impacting change

Read back account plan state, credits, current spend, Organization state, and the affected configuration separately. Keep these distinctions explicit:

- `actual spend`: metered charges incurred by resources.
- `remaining credits`: promotional balance, which can expire without usage.
- `account plan`: Free or Paid access model.
- `service fee`: price of the control-plane service itself.

Do not delete an Organization as an improvised credit-recovery step. Deletion can disrupt organization trails, policies, and member accounts, and AWS does not document it as restoring expired credits. Preserve evidence and use AWS Billing Support for expired-credit questions.
