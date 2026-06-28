from fastapi import APIRouter
from auth.views.register import send_register_otp, verify_register_otp
from auth.views.login import login
from auth.views.otp_login import send_otp, verify_otp
from auth.views.google_login import google_login
from auth.views.profile import update_profile, change_email_send_otp, change_email_verify_otp, get_profile
from auth.views.favorites import add_favorite, remove_favorite, get_favorites

auth_router = APIRouter(prefix="/api/auth", tags=["auth"])

auth_router.add_api_route("/register/send-otp", send_register_otp, methods=["POST"])
auth_router.add_api_route("/register/verify-otp", verify_register_otp, methods=["POST"])
auth_router.add_api_route("/login", login, methods=["POST"])
auth_router.add_api_route("/otp/send", send_otp, methods=["POST"])
auth_router.add_api_route("/otp/verify", verify_otp, methods=["POST"])
auth_router.add_api_route("/google", google_login, methods=["POST"])
auth_router.add_api_route("/profile", get_profile, methods=["GET"])
auth_router.add_api_route("/profile", update_profile, methods=["PUT"])
auth_router.add_api_route("/profile/change-email/send-otp", change_email_send_otp, methods=["POST"])
auth_router.add_api_route("/profile/change-email/verify-otp", change_email_verify_otp, methods=["POST"])
auth_router.add_api_route("/favorites", get_favorites, methods=["GET"])
auth_router.add_api_route("/favorites/{product_id}", add_favorite, methods=["POST"])
auth_router.add_api_route("/favorites/{product_id}", remove_favorite, methods=["DELETE"])
