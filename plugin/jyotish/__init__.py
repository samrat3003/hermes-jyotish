"""Hermes plugin entry point."""


def register(ctx):
    from .adapter import build
    from .schemas import SCHEMAS

    adapter = build(ctx)
    for schema in SCHEMAS:
        action = schema["name"].removeprefix("jyotish_")
        ctx.register_tool(name=schema["name"], toolset="jyotish", schema=schema, handler=adapter.handler(action))
    ctx.register_hook("post_llm_call", adapter.after_reply)
    ctx.register_command("people", handler=adapter.command(adapter.people_command), description="List saved birth charts")
    ctx.register_command("kundli", handler=adapter.command(adapter.kundli_command), description="Show a birth chart: /kundli name, or /kundli name D9")
    ctx.register_command("month", handler=adapter.command(adapter.month_command), description="Dasha dates for a month: /month name, or /month name next")
    ctx.register_command("kaal", handler=adapter.command(adapter.kaal_command), description="Today's good and bad times: /kaal name or town")
