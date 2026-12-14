from django.urls import path

from .views import candidate as c
from .views import ops
from .views import public as p
from .views import recruiter as r

urlpatterns = [
    # public
    path("", p.landing, name="landing"),
    path("map.json", p.map_data, name="map_data"),
    path("try/", p.try_it, name="try_it"),
    path("skills-preview/", p.skills_preview, name="skills_preview"),
    path("login/", p.SignInView.as_view(), name="login"),
    path("signup/", p.signup, name="signup"),
    path("logout/", p.sign_out, name="logout"),
    path("demo/<str:role>/", p.demo_login, name="demo_login"),

    # recruiter side
    path("hire/", r.dashboard, name="r_dashboard"),
    path("hire/jobs/new/", r.job_new, name="r_job_new"),
    path("hire/jobs/<int:pk>/", r.job_workspace, name="r_job"),
    path("hire/jobs/<int:pk>/edit/", r.job_edit, name="r_job_edit"),
    path("hire/jobs/<int:pk>/toggle/", r.job_toggle, name="r_job_toggle"),
    path("hire/jobs/<int:pk>/invite/<int:cid>/", r.invite, name="r_invite"),
    path("hire/jobs/<int:pk>/candidates/<int:cid>/", r.candidate_view, name="r_candidate"),
    path("hire/applications/<int:app_id>/status/", r.set_status, name="r_set_status"),
    path("hire/search/", r.talent_search, name="r_search"),

    # candidate side
    path("me/", c.dashboard, name="c_dashboard"),
    path("me/start/", c.onboarding, name="c_onboarding"),
    path("me/jobs/", c.jobs, name="c_jobs"),
    path("me/jobs/<int:pk>/", c.job_view, name="c_job"),
    path("me/jobs/<int:pk>/apply/", c.apply, name="c_apply"),
    path("me/applications/", c.applications, name="c_applications"),
    path("me/profile/", c.profile, name="c_profile"),

    # admin side
    path("ops/", ops.dashboard, name="ops_dashboard"),
    path("ops/users/", ops.users, name="ops_users"),
    path("ops/users/<int:uid>/toggle/", ops.user_toggle, name="ops_user_toggle"),
    path("ops/jobs/", ops.jobs, name="ops_jobs"),
    path("ops/jobs/<int:pk>/toggle/", ops.job_toggle, name="ops_job_toggle"),
    path("ops/candidates/", ops.candidates, name="ops_candidates"),
    path("ops/candidates/<int:cid>/", ops.candidate_detail, name="ops_candidate"),
]
