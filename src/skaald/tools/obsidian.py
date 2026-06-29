"""Obsidian vault client tools for agents."""

from obsidian_cli_wrapper import ObsidianCLICommandError
from pydantic_ai import FunctionToolset, RunContext, Tool

from skaald.models import AgentConfig, ErrorCode, ToolError, ToolResponse, ToolStatus
from skaald.tools.timing import timed_tool


@timed_tool
def search_obsidian(
    ctx: RunContext[AgentConfig],
    query: str,
    folder: str | None = None,
    limit: int = 10,
) -> ToolResponse[dict[str, object]]:
    """Search vault for text.

    Args:
        ctx: The agent's DI container
        query: Search query
        folder: Optional folder to limit search
        limit: Maximum results

    Returns:
        ToolResponse with search results

    """
    try:
        # If folder specified, verify it exists first
        if folder:
            folder_check = ctx.deps.obsidian_client.folder(path=folder)
            if "Error" in folder_check:
                return ToolResponse(
                    status=ToolStatus.ERROR,
                    message=f"folder '{folder}' does not exist",
                    error=ToolError(
                        error_code=ErrorCode.FILE_NOT_FOUND,
                        message="Parent dir for file paths does not exists.",
                    ),
                    tool_name="search_obsidian",
                )

        # Perform search
        results = ctx.deps.obsidian_client.search(
            query=query,
            path=folder,
            limit=limit,
        )

        if "Error" in results:
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"search failed for '{query}'",
                error=ToolError(
                    error_code=ErrorCode.SEARCH_FAILED,
                    message=results,
                ),
                tool_name="search_obsidian",
            )

        # Parse results
        results_lines = [line.strip() for line in results.split("\n") if line.strip()]

        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"search found {len(results_lines)} results for '{query}'",
            payload={
                "success": True,
                "results": results_lines,
                "query": query,
            },
            tool_name="search_obsidian",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"search failed for '{query}'",
            error=ToolError(
                error_code=ErrorCode.SEARCH_FAILED,
                message=str(e),
            ),
            tool_name="search_obsidian",
        )


def _read_file_with_links(
    ctx: RunContext[AgentConfig],
    file: str,
) -> tuple[str, list[str]] | None:
    """Read file content and extract outgoing links.

    Helper for resolve_links. Returns (content, links) or None if file not found.

    Args:
        ctx: The agent's DI container
        file: File name

    Returns:
        Tuple of (content, list of links) or None if not found

    """
    try:
        content = ctx.deps.obsidian_client.read(file=file)
        if "Error" in content:
            return None

        try:
            links_output = ctx.deps.obsidian_client.links(file=file)
            if links_output == "No links found." or "Error" in links_output:
                links = []
            else:
                links = [
                    line.strip() for line in links_output.split("\n") if line.strip()
                ]
        except ObsidianCLICommandError:
            links = []

        else:
            return (content, links)
    except ObsidianCLICommandError:
        return None


def _resolve_single_link(
    ctx: RunContext[AgentConfig],
    link: str,
    links_dict: dict[str, dict],
    depth_remaining: int,
) -> None:
    """Resolve a single link and add to links_dict.

    Helper for resolve_links. Modifies links_dict in place with recursive resolution.

    Args:
        ctx: The agent's DI container
        link: Link to resolve
        links_dict: Dictionary to accumulate resolved links (modified in place)
        depth_remaining: Recursion depth remaining

    """
    if "unresolved" in link or link in links_dict:
        return

    result = _read_file_with_links(ctx, link)
    if result is None:
        return

    content, nested_links = result
    links_dict[link] = {"content": content, "links": nested_links}

    # Recursively resolve nested links if depth remaining
    if depth_remaining > 0:
        for nested_link in nested_links:
            _resolve_single_link(ctx, nested_link, links_dict, depth_remaining - 1)


@timed_tool
def resolve_links(
    ctx: RunContext[AgentConfig],
    file: str,
    max_depth: int = 1,
) -> ToolResponse[dict[str, object]]:
    """Fetch and resolve links from a file.

    Args:
        ctx: The agent's DI container
        file: File name
        max_depth: Maximum recursion depth

    Returns:
        ToolResponse with file content and resolved link tree

    """
    try:
        # Read the initial file
        file_result = _read_file_with_links(ctx, file)
        if file_result is None:
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"failed to read note '{file}'",
                error=ToolError(
                    error_code=ErrorCode.FILE_NOT_FOUND,
                    message=f"Could not read file '{file}'",
                ),
                tool_name="resolve_links",
            )

        file_content, direct_links = file_result
        links_dict = {file: {"content": file_content, "links": direct_links}}

        # Resolve links recursively
        if max_depth > 0:
            for link in direct_links:
                _resolve_single_link(ctx, link, links_dict, max_depth - 1)

        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"resolved links for '{file}' (depth: {max_depth})",
            payload={
                "success": True,
                "file_name": file,
                "root_content": file_content,
                "direct_links": direct_links,
                "resolved_links": links_dict,
                "depth": max_depth,
            },
            tool_name="resolve_links",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"failed to resolve links for '{file}'",
            error=ToolError(
                error_code=ErrorCode.INTERNAL_ERROR,
                message=str(e),
            ),
            tool_name="resolve_links",
        )


@timed_tool
def get_files(
    ctx: RunContext[AgentConfig],
    folder: str | None = None,
    ext: str | None = None,
) -> ToolResponse[list[str]]:
    """Return a list of files under an obsidian folder.

    Args:
        ctx: The agent's DI container
        folder: filter by folder
        ext: filter by file extension

    Returns:
        ToolResponse with list of file paths

    """
    try:
        results = ctx.deps.obsidian_client.files(folder=folder, ext=ext)
        if "Error" in results:
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"Failed to find files under {folder or 'root'}",
                error=ToolError(
                    error_code=ErrorCode.FILE_NOT_FOUND,
                    message=results,
                ),
                tool_name="get_files",
            )
        files_list = [f.strip() for f in results.split("\n") if f.strip()]
        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"found {len(files_list)} files",
            payload=files_list,
            tool_name="get_files",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to list files under {folder or 'root'}",
            error=ToolError(
                error_code=ErrorCode.INTERNAL_ERROR,
                message=str(e),
            ),
            tool_name="get_files",
        )


@timed_tool
def note_exists(
    ctx: RunContext[AgentConfig],
    note: str,
) -> ToolResponse[bool]:
    """Check if an obsidian note exists.

    Args:
        ctx: The agent's DI container
        note: full file path of note relative to the vault root

    Returns:
        ToolResponse with boolean result

    """
    try:
        result = ctx.deps.obsidian_client.file(path=note)
        exists = "Error" not in result
        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"note '{note}' exists: {exists}",
            payload=exists,
            tool_name="note_exists",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to check if note '{note}' exists",
            error=ToolError(
                error_code=ErrorCode.INTERNAL_ERROR,
                message=str(e),
            ),
            tool_name="note_exists",
        )


@timed_tool
def folder_exists(
    ctx: RunContext[AgentConfig],
    folder: str,
) -> ToolResponse[bool]:
    """Check if an obsidian folder exists.

    Args:
        ctx: The agent's DI container
        folder: folder path relative to vault root

    Returns:
        ToolResponse with boolean result

    """
    try:
        result = ctx.deps.obsidian_client.folder(path=folder)
        exists = "Error" not in result
        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"folder '{folder}' exists: {exists}",
            payload=exists,
            tool_name="folder_exists",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to check if folder '{folder}' exists",
            error=ToolError(
                error_code=ErrorCode.INTERNAL_ERROR,
                message=str(e),
            ),
            tool_name="folder_exists",
        )


@timed_tool
def read_note(
    ctx: RunContext[AgentConfig],
    file: str,
) -> ToolResponse[dict[str, object]]:
    """Read a file from Obsidian vault by wikilink name.

    Args:
        ctx: The agent's DI container
        file: File name (resolved like [[wikilink]])

    Returns:
        ToolResponse with 'content' and 'links' (list of outgoing links)

    """
    try:
        content = ctx.deps.obsidian_client.read(file=file)
        if "Error" in content:
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"Failed to read note '{file}'",
                error=ToolError(
                    error_code=ErrorCode.FILE_NOT_FOUND,
                    message=content,
                ),
                tool_name="read_note",
            )

        # Try to get links
        try:
            links_output = ctx.deps.obsidian_client.links(file=file)
            if links_output == "No links found." or "Error" in links_output:
                links = []
            else:
                links = [
                    line.strip() for line in links_output.split("\n") if line.strip()
                ]
        except ObsidianCLICommandError:
            links = []

        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"read note '{file}'",
            payload={
                "content": content,
                "links": links,
                "file_name": file,
            },
            tool_name="read_note",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to read note '{file}'",
            error=ToolError(
                error_code=ErrorCode.INTERNAL_ERROR,
                message=str(e),
            ),
            tool_name="read_note",
        )


@timed_tool
def create_note(
    ctx: RunContext[AgentConfig],
    content: str,
    path: str,
) -> ToolResponse[dict[str, object]]:
    """Create a new file in Obsidian vault.

    Args:
        ctx: The agent's DI container
        content: File content
        path: Full file path with suffix relative to vault root
            (e.g., "1. The Party/Watsa Buhtfore.md")

    Returns:
        ToolResponse with creation status and file info

    """
    try:
        # Check if note already exists
        exists_check = ctx.deps.obsidian_client.file(path=path)
        if "Error" not in exists_check:
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"Note '{path}' already exists",
                error=ToolError(
                    error_code=ErrorCode.FILE_NOT_FOUND,
                    message=f"Note {path} already exists.",
                ),
                tool_name="create_note",
            )

        # Create the note
        output = ctx.deps.obsidian_client.create(content=content, path=path)
        if "Error" in output or output != f"Created: {path}":
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"Failed to create note '{path}'",
                error=ToolError(
                    error_code=ErrorCode.INTERNAL_ERROR,
                    message=output,
                ),
                tool_name="create_note",
            )

        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"created note '{path}'",
            payload={
                "success": True,
                "message": output,
                "file_path": path,
            },
            tool_name="create_note",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to create note '{path}'",
            error=ToolError(
                error_code=ErrorCode.INTERNAL_ERROR,
                message=str(e),
            ),
            tool_name="create_note",
        )


@timed_tool
def update_note(
    ctx: RunContext[AgentConfig],
    path: str,
    new_content: str,
) -> ToolResponse[dict[str, object]]:
    """Update contents to a file in Obsidian vault.

    Args:
        ctx: The agent's DI container
        path: Full file path with suffix relative to vault root
        new_content: Content to update the note with

    Returns:
        ToolResponse with update status

    """
    try:
        # Check if note exists
        exists_check = ctx.deps.obsidian_client.file(path=path)
        if "Error" in exists_check:
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"Note '{path}' does not exist",
                error=ToolError(
                    error_code=ErrorCode.FILE_NOT_FOUND,
                    message=f"File {path} does not exist.",
                ),
                tool_name="update_note",
            )

        # Update the note (overwrite content)
        output = ctx.deps.obsidian_client.create(path=path, content=new_content)
        if "Error" in output:
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"Failed to update note '{path}'",
                error=ToolError(
                    error_code=ErrorCode.INTERNAL_ERROR,
                    message=output,
                ),
                tool_name="update_note",
            )

        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"updated note '{path}'",
            payload={
                "success": True,
                "message": output,
                "file_name": path,
            },
            tool_name="update_note",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to update note '{path}'",
            error=ToolError(
                error_code=ErrorCode.INTERNAL_ERROR,
                message=str(e),
            ),
            tool_name="update_note",
        )


@timed_tool
def get_note_property(
    ctx: RunContext[AgentConfig],
    file: str,
    property_name: str,
) -> ToolResponse[dict[str, object]]:
    """Read a property (frontmatter) value from a file.

    Args:
        ctx: The agent's DI container
        file: File name
        property_name: Property name

    Returns:
        ToolResponse with property value

    """
    try:
        value = ctx.deps.obsidian_client.property_read(name=property_name, file=file)
        if "Error" in value:
            return ToolResponse(
                status=ToolStatus.ERROR,
                message=f"Failed to read property '{property_name}' from '{file}'",
                error=ToolError(
                    error_code=ErrorCode.FILE_NOT_FOUND,
                    message=value,
                ),
                tool_name="get_note_property",
            )

        return ToolResponse(
            status=ToolStatus.SUCCESS,
            message=f"read property '{property_name}' from '{file}'",
            payload={
                "success": True,
                "property": property_name,
                "value": value,
                "file_name": file,
            },
            tool_name="get_note_property",
        )
    except ObsidianCLICommandError as e:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"Failed to read property '{property_name}' from '{file}'",
            error=ToolError(
                error_code=ErrorCode.INTERNAL_ERROR,
                message=str(e),
            ),
            tool_name="get_note_property",
        )


@timed_tool
def get_templates(ctx: RunContext[AgentConfig]) -> ToolResponse[list[str]]:
    """Return all availiable templates in an obsidian vault.

    Args:
        ctx: The agent's DI container

    Returns:
        ToolResponse with results + context

    """
    return ToolResponse(
        status=ToolStatus.SUCCESS,
        message="found vault templates.",
        payload=ctx.deps.obsidian_client.templates().split("\n"),
        tool_name="get_templates",
    )


@timed_tool
def read_template(
    ctx: RunContext[AgentConfig],
    template_name: str,
) -> ToolResponse[str]:
    """Read the content of a specified obsidian vault template.

    Args:
        ctx: The agent's DI container
        template_name: the name of a vault template (use get_templates for a full list)

    Returns:
        ToolResponse with results + context

    """
    template = ctx.deps.obsidian_client.template_read(template_name)
    if "Error" in template:
        return ToolResponse(
            status=ToolStatus.ERROR,
            message=f"failed to load '{template_name}' template contents",
            error=ToolError(
                error_code=ErrorCode.FILE_NOT_FOUND,
                message=template,
            ),
            attempt_count=1,
            tool_name="get_template",
        )
    return ToolResponse(
        status=ToolStatus.SUCCESS,
        message=f"found '{template_name}' template",
        payload=template,
        attempt_count=1,
        tool_name="get_template",
    )


obsidian_toolset = FunctionToolset(
    tools=[
        Tool(create_note, takes_ctx=True),
        Tool(folder_exists, takes_ctx=True),
        Tool(get_files, takes_ctx=True),
        Tool(get_note_property, takes_ctx=True),
        Tool(get_templates, takes_ctx=True),
        Tool(note_exists, takes_ctx=True),
        Tool(read_note, takes_ctx=True),
        Tool(read_template, takes_ctx=True),
        Tool(resolve_links, takes_ctx=True),
        Tool(search_obsidian, takes_ctx=True),
        Tool(update_note, takes_ctx=True),
    ],
)
