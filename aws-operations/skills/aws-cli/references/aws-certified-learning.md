# AWS certified knowledge and official references

## AWS certifications (for operating teams safely)

- AWS Certified Cloud Practitioner
- AWS Certified Solutions Architect – Associate / Professional
- AWS Certified CloudOps Engineer – Associate
- AWS Certified Security – Specialty
- AWS Certified DevOps Engineer – Professional
- AWS Certified Advanced Networking – Specialty

Certification availability and retirement dates change. Check the current AWS
Certification catalog before treating a track as active; do not rely on retired
specialty titles such as Database Specialty.

Use certifications to align operating posture, not as proof of architectural completeness.

## AWS and AWS Security official references (authoritative)

- AWS documentation home: https://docs.aws.amazon.com/
- AWS CLI command reference: https://docs.aws.amazon.com/cli/latest/reference/
- AWS Well-Architected Framework: https://docs.aws.amazon.com/wellarchitected/
- AWS CLI setup: https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-getting-started.html
- IAM best practices: https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html
- AWS security and compliance overview: https://aws.amazon.com/architecture/security-identity-compliance/
- Service documentation index: https://aws.amazon.com/products/
- AWS Well-Architected Tool: https://wellarchitected.aws/
- AWS Trusted Advisor: https://aws.amazon.com/trusted-advisor/
- Cost management and budgets: https://docs.aws.amazon.com/cost-management/latest/userguide/
- Architecture whitepapers and best practices: https://aws.amazon.com/architecture/

## Service documentation entry points

- S3: https://docs.aws.amazon.com/AmazonS3/latest/userguide/
- S3 security best practices: https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html
- Lambda: https://docs.aws.amazon.com/lambda/latest/dg/
- Lambda security and permissions: https://docs.aws.amazon.com/lambda/latest/dg/lambda-permissions.html
- EC2: https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/
- ECS: https://docs.aws.amazon.com/AmazonECS/latest/developerguide/
- EKS: https://docs.aws.amazon.com/eks/latest/userguide/
- RDS: https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/
- VPC and networking: https://docs.aws.amazon.com/vpc/latest/userguide/
- CloudFront: https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/
- API Gateway: https://docs.aws.amazon.com/apigateway/
- CloudFormation: https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/
- Organizations: https://docs.aws.amazon.com/organizations/latest/userguide/

## Certified learning and practice

- AWS Skill Builder (official learning): https://explore.skillbuilder.aws/
- AWS Certification catalog: https://aws.amazon.com/certification/
- AWS re:Invent session archive: https://www.youtube.com/@AWSEvents
- AWS Labs and reference patterns: https://docs.aws.amazon.com/architecture/

## Build-to-run workflow discipline

1. Read service docs first (quotas, defaults, regional limits).
2. Confirm required IAM conditions and resource policies before deployment.
3. Test in staging in an account that mirrors production security boundaries.
4. Validate with read-only commands before write operations.
5. Capture audit-friendly notes for all significant changes (time, account, resource ARNs, approver).
