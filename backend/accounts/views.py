from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.jwt_auth import set_jwt_cookies
from dj_rest_auth.registration.views import RegisterView, SocialLoginView


class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter
    client_class = OAuth2Client
    callback_url = "http://localhost:5173"


class Inscription(RegisterView):
    """Inscription puis connexion immédiate : les jetons sont déposés dans les cookies, comme à la connexion."""

    def create(self, request, *args, **kwargs):
        reponse = super().create(request, *args, **kwargs)
        set_jwt_cookies(reponse, self.access_token, self.refresh_token)
        return reponse
