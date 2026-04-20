#!/usr/bin/env python3
"""
Efteling AWS Cognito authenticatie.

Gebruikt de Cognito User Pool van Efteling (ID/ClientID/Secret zijn
gedecrypteerd uit de publieke Android APK) om met een bestaand Efteling
account in te loggen en een Bearer access-token te verkrijgen.
"""
from __future__ import annotations

import base64
import hmac
import hashlib
from typing import Optional

import boto3
from botocore.exceptions import ClientError

import efteling_config as config


class EftelingAuth:
    """AWS Cognito authenticatie voor Efteling API."""

    def __init__(self) -> None:
        self.pool_id = self._decrypt(config.ENCRYPTED_POOL_ID)
        self.client_id = self._decrypt(config.ENCRYPTED_CLIENT_ID)
        self.client_secret = self._decrypt(config.ENCRYPTED_CLIENT_SECRET)
        self.region = config.AWS_REGION

        self.cognito_client = boto3.client("cognito-idp", region_name=self.region)

        self.access_token: Optional[str] = None
        self.id_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.token_type: Optional[str] = None

    @staticmethod
    def _decrypt(encrypted: str) -> str:
        """Decrypt the same way the Android app does (sources/Nn/b.java).

        Reverse + bitwise NOT, daarna +17 met overflow correctie.
        """
        decoded = base64.b64decode(encrypted)
        length = len(decoded)

        temp = bytearray(length)
        for i in range(length):
            temp[(length - i) - 1] = (~decoded[i]) & 0xFF

        result = bytearray(length)
        for i in range(length):
            value = temp[i] + 17
            result[i] = value if value <= 255 else temp[i] - 238

        return result.decode("utf-8")

    def _get_secret_hash(self, username: str) -> str:
        """Cognito SECRET_HASH voor client met client-secret."""
        message = (username + self.client_id).encode("utf-8")
        secret = self.client_secret.encode("utf-8")
        digest = hmac.new(secret, message, hashlib.sha256).digest()
        return base64.b64encode(digest).decode()

    def login(self, username: Optional[str] = None,
              password: Optional[str] = None,
              verbose: bool = True) -> dict:
        """Log in met een Efteling account en krijg tokens terug."""
        username = username or config.EFTELING_USERNAME
        password = password or config.EFTELING_PASSWORD
        if not username or not password:
            raise ValueError(
                "Geen credentials gevonden. Zet EFTELING_USERNAME + "
                "EFTELING_PASSWORD als env var, in een .env-file, of geef "
                "ze mee via de API."
            )

        if verbose:
            print(f"[AUTH] Inloggen als {username} (region={self.region})")

        try:
            response = self.cognito_client.initiate_auth(
                ClientId=self.client_id,
                AuthFlow="USER_PASSWORD_AUTH",
                AuthParameters={
                    "USERNAME": username,
                    "PASSWORD": password,
                    "SECRET_HASH": self._get_secret_hash(username),
                },
            )

            if "ChallengeName" in response:
                raise RuntimeError(
                    f"Cognito challenge vereist: {response['ChallengeName']}"
                )

            auth_result = response["AuthenticationResult"]
            self.access_token = auth_result["AccessToken"]
            self.id_token = auth_result["IdToken"]
            self.refresh_token = auth_result.get("RefreshToken")
            self.token_type = auth_result["TokenType"]
            expires_in = auth_result.get("ExpiresIn", 0)

            if verbose:
                print(f"[AUTH] OK (token geldig voor {expires_in // 60} min)")

            return {
                "access_token": self.access_token,
                "id_token": self.id_token,
                "refresh_token": self.refresh_token,
                "token_type": self.token_type,
                "expires_in": expires_in,
            }

        except ClientError as e:
            err = e.response["Error"]
            raise RuntimeError(f"Cognito {err['Code']}: {err['Message']}") from e

    def get_access_token(self) -> Optional[str]:
        return self.access_token

    def is_authenticated(self) -> bool:
        return self.access_token is not None


if __name__ == "__main__":
    tokens = EftelingAuth().login()
    print("Access token:", tokens["access_token"][:40] + "...")
