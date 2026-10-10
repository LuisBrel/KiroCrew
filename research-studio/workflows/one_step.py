# Validated fixed program sent to KiroCrew's workflow endpoint. Inputs stay in args.
META = {"name": "research-studio-step", "description": "One bounded, named Research Studio agent call.", "phases": ["work"]}
async def workflow(ctx):
    ctx.phase("work")
    result = await ctx.agent(ctx.args["prompt"], agent=ctx.args["agent"], model=ctx.args["model"], label="Research Studio")
    if result is None:
        return {"ok": False, "error": "The host returned no agent result."}
    return {"ok": True, "payload": result}
