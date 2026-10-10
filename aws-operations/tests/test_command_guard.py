"""Tests for skills/aws-cli/scripts/aws_command_guard.py.

Offline: the AWS CLI is never run. ``run()`` gets a fake runner that records calls.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "aws-cli" / "scripts" / "aws_command_guard.py"

PROD = "111122223333"
NONPROD = "444455556666"
UNLISTED = "777788889999"
KEY_ID = "AKIAIOSFODNN7EXAMPLE"
CLASSIFICATION_ENV = ("AWS_OPERATIONS_DATA_DIR", "AWS_OPERATIONS_PRODUCTION_ACCOUNTS",
                      "AWS_OPERATIONS_NON_PRODUCTION_ACCOUNTS")


def _load():
    spec = importlib.util.spec_from_file_location("aws_command_guard_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


G = _load()
RO = ["--profile", "ro", "--region", "eu-west-1"]
ADMIN = ["--profile", "ops-admin", "--region", "eu-west-1"]


class GuardCase(unittest.TestCase):
    def setUp(self) -> None:
        env = patch.dict(os.environ, {})
        env.start()
        self.addCleanup(env.stop)
        for name in CLASSIFICATION_ENV:
            os.environ.pop(name, None)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.config = self.tmp / "config.json"
        self.config.write_text(json.dumps({"productionAccounts": [PROD],
                                           "nonProductionAccounts": [NONPROD]}), encoding="utf-8")

    def ev(self, *args: str, **kw):
        kw.setdefault("config", str(self.config))
        return G.evaluate(list(args), **kw)

    def approved(self, *args: str, account: str = NONPROD, **kw):
        return self.ev(*args, approve_write=True, account=account, **kw)

    def assertAllow(self, verdict, cls=None):
        self.assertEqual(verdict["verdict"], "allow", verdict["reasons"])
        self.assertEqual(verdict["reasons"], [])
        if cls:
            self.assertEqual(verdict["class"], cls)

    def assertRefuse(self, verdict, rule=None, cls=None):
        self.assertEqual(verdict["verdict"], "refuse", verdict)
        self.assertTrue(verdict["reasons"])
        if rule:
            self.assertTrue(any(r.startswith(f"Rule {rule}") for r in verdict["reasons"]), verdict["reasons"])
        if cls:
            self.assertEqual(verdict["class"], cls)

    def template(self, name: str, text: str) -> str:
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return str(path)


class RuleA(GuardCase):
    def test_local_commands_need_no_profile(self):
        for args in (["--version"], ["help"], ["ec2", "help"], ["ec2", "describe-instances", "help"],
                     ["configure", "list-profiles"]):
            with self.subTest(args=args):
                v = self.ev(*args)
                self.assertAllow(v, "local")
                self.assertIsNone(v["profile"])

    def test_configure_list_needs_profile(self):
        self.assertAllow(self.ev("configure", "list", "--profile", "ro"), "local")
        self.assertRefuse(self.ev("configure", "list"), "B", "local")

    def test_other_configure_subcommands_are_credential(self):
        for args in (["configure"], ["configure", "get", "aws_access_key_id", "--profile", "ro"],
                     ["configure", "set", "region", "eu-west-1", "--profile", "ro"],
                     ["configure", "export-credentials", "--profile", "ro"],
                     ["configure", "import", "--csv", "file://creds.csv"]):
            with self.subTest(args=args):
                self.assertRefuse(self.ev(*args, approve_write=True, account=NONPROD), "A", "credential")

    def test_help_as_an_option_value_is_not_local(self):
        v = self.ev("ssm", "put-parameter", "--name", "x", "--value", "help", *RO)
        self.assertRefuse(v, "G", "write")


class RuleB(GuardCase):
    def test_missing_profile_refused(self):
        self.assertRefuse(self.ev("ec2", "describe-instances", "--region", "eu-west-1"), "B")

    def test_default_duplicate_and_empty_profiles_refused(self):
        for args in (["--profile", "default"], ["--profile", "Default"], ["--profile", "a", "--profile", "b"],
                     ["--profile="], ["--profile"]):
            with self.subTest(args=args):
                self.assertRefuse(self.ev("ec2", "describe-instances", "--region", "eu-west-1", *args), "B")

    def test_read_with_admin_profile_refused(self):
        self.assertRefuse(self.ev("ec2", "describe-instances", *ADMIN), "B", "read")

    def test_read_with_read_only_profile_allowed(self):
        v = self.ev("ec2", "describe-instances", "--profile=ro", "--region=eu-west-1")
        self.assertAllow(v, "read")
        self.assertEqual((v["profile"], v["region"]), ("ro", "eu-west-1"))

    def test_admin_profile_allowed_for_approved_write(self):
        self.assertAllow(self.approved("ec2", "run-instances", "--image-id", "ami-1", *ADMIN), "write")


class RuleC(GuardCase):
    def test_missing_region_refused_for_regional_service(self):
        self.assertRefuse(self.ev("ec2", "describe-instances", "--profile", "ro"), "C")

    def test_global_services_need_no_region(self):
        for service, op in (("iam", "list-users"), ("sts", "get-caller-identity"),
                            ("route53", "list-hosted-zones"), ("cloudfront", "list-distributions"),
                            ("organizations", "describe-organization"), ("account", "get-contact-information"),
                            ("route53domains", "list-domains")):
            with self.subTest(service=service):
                self.assertAllow(self.ev(service, op, "--profile", "ro"), "read")

    def test_region_given_allowed(self):
        self.assertAllow(self.ev("ec2", "describe-instances", *RO), "read")


class RuleD(GuardCase):
    CREDENTIAL_OPS = [
        ("sts", "get-session-token"), ("sts", "assume-role"), ("sts", "assume-role-with-saml"),
        ("sts", "assume-role-with-web-identity"), ("sts", "get-federation-token"),
        ("ecr", "get-login-password"), ("ecr", "get-authorization-token"),
        ("ecr-public", "get-login-password"), ("ecr-public", "get-authorization-token"),
        ("codeartifact", "get-authorization-token"),
        ("iam", "create-access-key"), ("iam", "create-service-specific-credential"),
        ("iam", "reset-service-specific-credential"), ("iam", "create-login-profile"),
        ("iam", "update-login-profile"), ("rds", "generate-db-auth-token"), ("eks", "get-token"),
        ("secretsmanager", "get-secret-value"), ("secretsmanager", "batch-get-secret-value"),
        ("cognito-idp", "initiate-auth"), ("cognito-idp", "admin-initiate-auth"),
        ("sso", "get-role-credentials"), ("s3", "presign"),
    ]

    def test_every_credential_operation_refused_even_with_approval(self):
        for service, op in self.CREDENTIAL_OPS:
            with self.subTest(op=f"{service} {op}"):
                v = self.approved(service, op, *ADMIN, confirm_production=NONPROD)
                self.assertRefuse(v, "D", "credential")

    def test_ssm_decryption_refused_plain_read_allowed(self):
        for op in ("get-parameter", "get-parameters", "get-parameters-by-path", "get-parameter-history"):
            with self.subTest(op=op):
                self.assertRefuse(self.ev("ssm", op, "--name", "x", "--with-decryption", *RO), "D", "credential")
                self.assertAllow(self.ev("ssm", op, "--name", "x", *RO), "read")

    def test_environment_printing_reads_need_query(self):
        for service, op in (("lambda", "get-function"), ("lambda", "get-function-configuration"),
                            ("ecs", "describe-task-definition")):
            with self.subTest(op=f"{service} {op}"):
                self.assertRefuse(self.ev(service, op, "--function-name", "f", *RO), "D", "credential")
                self.assertAllow(self.ev(service, op, "--function-name", "f", "--query", "Configuration.Runtime",
                                         *RO), "read")

    def test_query_selecting_environment_refused(self):
        v = self.ev("lambda", "get-function-configuration", "--function-name", "f",
                    "--query", "Environment.Variables", *RO)
        self.assertRefuse(v, "D", "credential")

    def test_secret_material_in_arguments_refused(self):
        cases = (["--tags", f"Key=k,Value={KEY_ID}"], ["--password", "x"], ["--password=x"],
                 ["--secret-access-key", "x"], ["--session-token", "x"], ["--debug"])
        for extra in cases:
            with self.subTest(extra=extra):
                self.assertRefuse(self.approved("ec2", "create-tags", *ADMIN, *extra), "D", "credential")
        self.assertAllow(self.approved("ec2", "create-tags", "--tags", "Key=k,Value=v", *ADMIN), "write")


class RuleE(GuardCase):
    API = ["--rest-api-id", "a1", "--resource-id", "r1"]

    def test_data_trace_patch_refused(self):
        for patch_op in ("op=replace,path=/*/*/logging/dataTrace,value=true",
                         "op=replace,path=/*/*/logging/dataTrace,value='TRUE'",
                         '[{"op": "replace", "path": "/*/*/logging/dataTrace", "value": "true"}]',
                         '[{"value": "true", "op": "replace", "path": "/*/*/logging/dataTrace"}]'):
            with self.subTest(patch_op=patch_op):
                v = self.approved("apigateway", "update-stage", "--rest-api-id", "a1", "--stage-name", "prod",
                                  "--patch-operations", patch_op, *ADMIN)
                self.assertRefuse(v, "E1", "forbidden")

    def test_data_trace_enabled_setting_refused(self):
        v = self.approved("apigatewayv2", "update-stage", "--api-id", "a1", "--stage-name", "prod",
                          "--default-route-settings", "DataTraceEnabled=true,LoggingLevel=INFO", *ADMIN)
        self.assertRefuse(v, "E1", "forbidden")

    def test_data_trace_in_template_file_refused(self):
        yaml_path = self.template("stage.yaml", "Resources:\n  Stage:\n    Properties:\n"
                                                "      MethodSettings:\n        - DataTraceEnabled: true\n")
        v = self.approved("cloudformation", "deploy", "--template-file", yaml_path, "--stack-name", "s", *ADMIN)
        self.assertRefuse(v, "E1", "forbidden")
        json_path = self.template("stage.json", '{"MethodSettings": [{"DataTraceEnabled": true}]}')
        v = self.approved("cloudformation", "create-stack", "--stack-name", "s",
                          "--template-body", f"file://{json_path}", *ADMIN)
        self.assertRefuse(v, "E1", "forbidden")

    def test_data_trace_false_allowed_with_approval(self):
        v = self.approved("apigateway", "update-stage", "--rest-api-id", "a1", "--stage-name", "prod",
                          "--patch-operations", "op=replace,path=/*/*/logging/dataTrace,value=false", *ADMIN)
        self.assertAllow(v, "write")
        yaml_path = self.template("off.yaml", "MethodSettings:\n  - DataTraceEnabled: false\n")
        self.assertAllow(self.approved("cloudformation", "deploy", "--template-file", yaml_path,
                                       "--stack-name", "s", *ADMIN), "write")

    def test_put_method_none_refused_options_allowed(self):
        v = self.approved("apigateway", "put-method", *self.API, "--http-method", "GET",
                          "--authorization-type", "NONE", *ADMIN)
        self.assertRefuse(v, "E2", "forbidden")
        v = self.approved("apigateway", "put-method", *self.API, "--http-method", "OPTIONS",
                          "--authorization-type", "NONE", *ADMIN)
        self.assertAllow(v, "write")

    def test_update_method_patch_to_none(self):
        patch_op = "op=replace,path=/authorizationType,value=NONE"
        v = self.approved("apigateway", "update-method", *self.API, "--http-method", "POST",
                          "--patch-operations", patch_op, *ADMIN)
        self.assertRefuse(v, "E2", "forbidden")
        v = self.approved("apigateway", "update-method", *self.API, "--http-method", "OPTIONS",
                          "--patch-operations", patch_op, *ADMIN)
        self.assertAllow(v, "write")

    def test_http_api_routes(self):
        for key in ("GET /x", "$default"):
            with self.subTest(key=key):
                self.assertRefuse(self.approved("apigatewayv2", "create-route", "--api-id", "a1",
                                                "--route-key", key, *ADMIN), "E2", "forbidden")
        v = self.approved("apigatewayv2", "create-route", "--api-id", "a1", "--route-key", "GET /x",
                          "--authorization-type", "JWT", "--authorizer-id", "z1", *ADMIN)
        self.assertAllow(v, "write")
        v = self.approved("apigatewayv2", "create-route", "--api-id", "a1", "--route-key", "GET /x",
                          "--authorization-type", "NONE", *ADMIN)
        self.assertRefuse(v, "E2", "forbidden")

    def test_websocket_routes(self):
        for key in ("sendMessage", "$disconnect"):
            with self.subTest(key=key):
                self.assertAllow(self.approved("apigatewayv2", "create-route", "--api-id", "a1", "--route-key", key,
                                               "--authorization-type", "NONE", *ADMIN), "write")
        v = self.approved("apigatewayv2", "create-route", "--api-id", "a1", "--route-key", "$connect",
                          "--authorization-type", "NONE", *ADMIN)
        self.assertRefuse(v, "E2", "forbidden")

    def test_quick_create_http_api_refused(self):
        v = self.approved("apigatewayv2", "create-api", "--name", "n", "--protocol-type", "HTTP",
                          "--target", "arn:aws:lambda:eu-west-1:444455556666:function:f", *ADMIN)
        self.assertRefuse(v, "E2", "forbidden")

    def test_function_url_auth(self):
        v = self.approved("lambda", "create-function-url-config", "--function-name", "f", "--auth-type", "NONE",
                          *ADMIN)
        self.assertRefuse(v, "E2", "forbidden")
        v = self.approved("lambda", "add-permission", "--function-name", "f", "--action", "lambda:InvokeFunctionUrl",
                          "--principal", "*", "--statement-id", "s", "--function-url-auth-type", "NONE", *ADMIN)
        self.assertRefuse(v, "E2", "forbidden")
        v = self.approved("lambda", "create-function-url-config", "--function-name", "f",
                          "--auth-type", "AWS_IAM", *ADMIN)
        self.assertAllow(v, "write")

    def test_unauthenticated_template_refused(self):
        for name, text in (("a.yaml", "Properties:\n  AuthorizationType: NONE\n"),
                           ("b.json", '{"Properties": {"AuthType": "NONE"}}')):
            with self.subTest(name=name):
                path = self.template(name, text)
                v = self.approved("cloudformation", "deploy", "--template-file", path, "--stack-name", "s", *ADMIN)
                self.assertRefuse(v, "E2", "forbidden")
        path = self.template("ok.yaml", "Properties:\n  AuthorizationType: AWS_IAM\n")
        self.assertAllow(self.approved("cloudformation", "deploy", "--template-file", path,
                                       "--stack-name", "s", *ADMIN), "write")


class RuleF(GuardCase):
    def test_read_operations(self):
        for service, op in (("ec2", "describe-instances"), ("s3api", "list-buckets"), ("logs", "get-log-events"),
                            ("dynamodb", "batch-get-item"), ("cloudtrail", "lookup-events"),
                            ("apigatewayv2", "export-api"),
                            ("cloudformation", "validate-template"), ("s3", "ls"),
                            ("s3api", "head-bucket"), ("s3api", "head-object")):
            with self.subTest(op=f"{service} {op}"):
                self.assertAllow(self.ev(service, op, *RO), "read")
        self.assertAllow(self.ev("sts", "get-caller-identity", "--profile", "ro"), "read")
        self.assertAllow(self.ev("ce", "search-products", *RO), "read")

    def test_everything_else_is_a_write(self):
        for service, op in (("ec2", "run-instances"), ("s3", "cp"), ("s3", "sync"), ("ec2", "frobnicate-things"),
                            ("cloudformation", "deploy")):
            with self.subTest(op=f"{service} {op}"):
                self.assertRefuse(self.ev(service, op, *RO), "G", "write")


class RuleG(GuardCase):
    WRITE = ("ec2", "run-instances", "--image-id", "ami-1", *ADMIN)

    def test_write_needs_approval(self):
        self.assertRefuse(self.ev(*self.WRITE, account=NONPROD), "G", "write")

    def test_write_needs_account(self):
        self.assertRefuse(self.ev(*self.WRITE, approve_write=True), "G", "write")
        self.assertRefuse(self.ev(*self.WRITE, approve_write=True, account="12345"), "G", "write")

    def test_unlisted_account_is_production(self):
        v = self.approved(*self.WRITE, account=UNLISTED)
        self.assertRefuse(v, "G", "write")
        self.assertEqual(v["environment"], "production")

    def test_non_production_write_allowed_without_confirmation(self):
        v = self.approved(*self.WRITE, account=NONPROD)
        self.assertAllow(v, "write")
        self.assertEqual(v["environment"], "non-production")

    def test_production_confirmation(self):
        v = self.approved(*self.WRITE, account=PROD, confirm_production=PROD)
        self.assertAllow(v, "write")
        self.assertEqual(v["environment"], "production")
        self.assertRefuse(self.approved(*self.WRITE, account=PROD, confirm_production=NONPROD), "G")
        self.assertRefuse(self.approved(*self.WRITE, account=PROD), "G")

    def test_environment_variable_classification(self):
        with patch.dict(os.environ, {"AWS_OPERATIONS_NON_PRODUCTION_ACCOUNTS": f"{UNLISTED}, bad"}):
            v = self.ev(*self.WRITE, approve_write=True, account=UNLISTED, config=None)
            self.assertAllow(v, "write")
            self.assertEqual(v["environment"], "non-production")
        with patch.dict(os.environ, {"AWS_OPERATIONS_PRODUCTION_ACCOUNTS": NONPROD}):
            self.assertRefuse(self.approved(*self.WRITE, account=NONPROD), "G")
        with patch.dict(os.environ, {"AWS_OPERATIONS_DATA_DIR": str(self.tmp)}):
            self.assertAllow(self.ev(*self.WRITE, approve_write=True, account=NONPROD, config=None), "write")

    def test_read_reports_environment_only_with_account(self):
        self.assertIsNone(self.ev("ec2", "describe-instances", *RO)["environment"])
        self.assertEqual(self.ev("ec2", "describe-instances", *RO, account=PROD)["environment"], "production")


class RuleH(GuardCase):
    def test_bad_service_tokens_refused(self):
        for service in ("EC2", "ec2;rm", "ec2 ", "s3_api"):
            with self.subTest(service=service):
                self.assertRefuse(self.ev(service, "describe-instances", *RO), "H")
        self.assertRefuse(self.ev("--instance-ids", "i-1", "ec2", "describe-instances", *RO), "H")
        self.assertRefuse(self.ev("--profile", "ro"), "H")
        self.assertAllow(self.ev("ec2", "describe-instances", *RO), "read")


class LoadClassification(GuardCase):
    def test_merges_file_and_environment(self):
        path = self.template("c.json", json.dumps({"productionAccounts": [PROD, "x", 123],
                                                   "nonProductionAccounts": [NONPROD, PROD]}))
        with patch.dict(os.environ, {"AWS_OPERATIONS_NON_PRODUCTION_ACCOUNTS": UNLISTED}):
            production, non_production = G.load_classification(path)
        self.assertEqual(production, frozenset({PROD}))
        self.assertEqual(non_production, frozenset({NONPROD, UNLISTED}))

    def test_missing_file_is_empty(self):
        self.assertEqual(G.load_classification(str(self.tmp / "nope.json")), (frozenset(), frozenset()))


class Redact(unittest.TestCase):
    def test_masks_key_id(self):
        self.assertEqual(G.redact(f"key {KEY_ID} end"), "key AKIA...MPLE end")

    def test_redacts_json_secret(self):
        out = G.redact('{"AccessKeyId": "%s", "SecretAccessKey": "wJalr/abc+123", "SessionToken": "IQo"}' % KEY_ID)
        self.assertNotIn("wJalr", out)
        self.assertNotIn("IQo", out)
        self.assertIn('"SecretAccessKey": "[REDACTED]"', out)
        self.assertIn("AKIA...MPLE", out)

    def test_redacts_ini_and_key_value(self):
        out = G.redact("[p]\naws_access_key_id = %s\naws_secret_access_key = wJalr/abc\n" % KEY_ID)
        self.assertIn("aws_secret_access_key = [REDACTED]", out)
        self.assertNotIn("wJalr", out)
        self.assertEqual(G.redact("Password=hunter2,User=x"), "Password=[REDACTED],User=x")


class FakeRunner:
    def __init__(self, *responses):
        self.calls: list[tuple[list[str], dict]] = []
        self.responses = list(responses)

    def __call__(self, cmd, **kwargs):
        self.calls.append((list(cmd), kwargs))
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        return response


def _proc(returncode=0, stdout="", stderr=""):
    return types.SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


class Run(GuardCase):
    def call(self, args, runner, **kw):
        out, err = io.StringIO(), io.StringIO()
        kw.setdefault("config", str(self.config))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = G.run(args, runner=runner, aws_binary="fake-aws", **kw)
        return code, out.getvalue(), err.getvalue()

    def test_refused_command_never_calls_runner(self):
        runner = FakeRunner()
        code, out, _ = self.call(["ec2", "describe-instances"], runner)
        self.assertEqual(code, 2)
        self.assertEqual(runner.calls, [])
        self.assertEqual(json.loads(out)["verdict"], "refuse")

    def test_read_runs_once_with_clean_env_and_redacted_output(self):
        runner = FakeRunner(_proc(0, f'{{"AccessKeyId": "{KEY_ID}"}}', "warn SessionToken=abc"))
        with patch.dict(os.environ, {"AWS_ACCESS_KEY_ID": KEY_ID, "AWS_PROFILE": "x", "AWS_SESSION_TOKEN": "t"}):
            code, out, err = self.call(["ec2", "describe-instances", *RO], runner)
        self.assertEqual(code, 0)
        self.assertEqual(len(runner.calls), 1)
        cmd, kwargs = runner.calls[0]
        self.assertEqual(cmd, ["fake-aws", "ec2", "describe-instances", *RO])
        for name in ("AWS_ACCESS_KEY_ID", "AWS_PROFILE", "AWS_SESSION_TOKEN"):
            self.assertNotIn(name, kwargs["env"])
        self.assertEqual(kwargs["env"]["AWS_PAGER"], "")
        self.assertIs(kwargs["stdin"], subprocess.DEVNULL)
        self.assertTrue(kwargs["capture_output"])
        self.assertEqual(kwargs["timeout"], 120)
        self.assertNotIn(KEY_ID, out)
        self.assertIn("AKIA...MPLE", out)
        self.assertIn("SessionToken=[REDACTED]", err)

    def test_write_with_account_mismatch_is_not_run(self):
        runner = FakeRunner(_proc(0, json.dumps({"Account": UNLISTED, "Arn": "arn:x"})))
        code, out, _ = self.call(["ec2", "run-instances", "--image-id", "ami-1", *ADMIN], runner,
                                 approve_write=True, account=NONPROD)
        self.assertEqual(code, 2)
        self.assertEqual(len(runner.calls), 1)
        self.assertEqual(runner.calls[0][0], ["fake-aws", "sts", "get-caller-identity", "--profile", "ops-admin",
                                              "--region", "eu-west-1", "--output", "json", "--no-cli-pager"])
        self.assertNotIn(UNLISTED, out)
        self.assertIn("mismatch", json.loads(out)["reasons"][0])

    def test_write_with_matching_account_runs(self):
        runner = FakeRunner(_proc(0, json.dumps({"Account": NONPROD})), _proc(0, '{"Instances": []}'))
        args = ["ec2", "run-instances", "--image-id", "ami-1", *ADMIN]
        code, out, _ = self.call(args, runner, approve_write=True, account=NONPROD)
        self.assertEqual(code, 0)
        self.assertEqual([c[0][1:3] for c in runner.calls], [["sts", "get-caller-identity"], args[:2]])
        self.assertEqual(runner.calls[1][0], ["fake-aws", *args])
        self.assertIn("Instances", out)

    def test_global_write_identity_check_defaults_region(self):
        runner = FakeRunner(_proc(255, "", "expired"))
        code, _, _ = self.call(["iam", "create-role", "--role-name", "r", "--profile", "ops-admin"], runner,
                               approve_write=True, account=NONPROD)
        self.assertEqual(code, 2)
        self.assertIn("us-east-1", runner.calls[0][0])
        self.assertEqual(len(runner.calls), 1)

    def test_timeout_returns_124_and_cli_return_code_passes_through(self):
        runner = FakeRunner(subprocess.TimeoutExpired(["fake-aws"], 5))
        self.assertEqual(self.call(["ec2", "describe-instances", *RO], runner, timeout=5)[0], 124)
        runner = FakeRunner(_proc(254, "", "An error occurred"))
        self.assertEqual(self.call(["ec2", "describe-instances", *RO], runner)[0], 254)

    def test_missing_aws_binary(self):
        runner = FakeRunner()
        with patch.object(G.shutil, "which", return_value=None), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            code = G.run(["ec2", "describe-instances", *RO], runner=runner)
        self.assertEqual(code, 2)
        self.assertEqual(runner.calls, [])
        self.assertIn("not found", err.getvalue())


class Main(GuardCase):
    def call(self, argv):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = G.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_check_allows_and_refuses(self):
        code, out, _ = self.call(["check", "--", "iam", "list-users", "--profile", "ro"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["verdict"], "allow")
        code, out, _ = self.call(["check", "--", "iam", "list-users"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["verdict"], "refuse")

    def test_check_passes_guard_flags(self):
        argv = ["check", "--approve-write", "--account", NONPROD, "--config", str(self.config), "--",
                "ec2", "run-instances", *ADMIN]
        self.assertEqual(self.call(argv)[0], 0)

    def test_usage_errors(self):
        for argv in (["check", "iam", "list-users"], ["check", "--"], ["--", "iam", "list-users"],
                     ["check", "--timeout", "901", "--", "iam", "list-users", "--profile", "ro"],
                     ["check", "--approve", "--", "iam", "list-users", "--profile", "ro"]):
            with self.subTest(argv=argv):
                code, _, err = self.call(argv)
                self.assertEqual(code, 2)
                self.assertIn("usage:", err)


if __name__ == "__main__":
    unittest.main()
