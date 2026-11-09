"""The single Venture package's route contribution."""
def register_routes(ctx=None):
    from .workspace.routes import register_routes as workspace_routes
    from .records.routes import register_routes as record_routes
    from .backend.permission_probe import register_routes as probe_routes
    from .backend.web_switch import register_routes as switch_routes
    from .views.routes import register_routes as view_routes
    return workspace_routes(ctx) + record_routes(ctx) + probe_routes(ctx) + switch_routes(ctx) + view_routes(ctx)


async def on_startup(ctx=None):
    """App start: put the owner's web switch setting back on the research roles' templates."""
    from .backend.web_switch import on_startup as web_switch_start
    await web_switch_start(ctx)
