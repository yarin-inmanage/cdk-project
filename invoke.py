import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

# Local dev target — matches app.py ("dev" always, locally) and the root
# stack id "Welcome" used by cdk.out artifacts.
STAGE = "dev"
ROOT_STACK_NAME = "Welcome"
AWS_PROFILE = "default"
AWS_REGION = "us-eastern-1"

# DB_HOST=localhost in .env resolves to the Lambda Docker container itself,
# not the host machine — sam local invoke needs host.docker.internal to
# reach the MySQL instance running on the host.
# _DB_HOST_OVERRIDE = "host.docker.internal"
# _DB_HOST_OVERRIDE = "salatlab.inmanage.com"
_DB_HOST_OVERRIDE = os.environ.get("DB_HOST", "host.docker.internal")

class EventsNavigator:
    def __init__(self, base_dir):
        self.base_dir = base_dir
        self.tree_items = []
        self.selected_index = 0
        self.expanded_folders = set()
        self.current_project = None
        self.current_view = "projects"  # "projects" or "events"
        self._lambda_template_index = None
        self._nested_stack_id_index = None
        self._shared_layer_arn_cache = None
        self._merged_dir_cache = {}   # (code_path, shared_path) -> temp_dir
        self.build_tree()

    def build_tree(self):
        """Build tree based on current view"""
        self.tree_items = []

        if self.current_view == "projects":
            self._scan_projects()
        elif self.current_view == "events":
            self._scan_events()

    def _scan_projects(self):
        """List all projects in api/ folder"""
        try:
            entries = sorted(os.listdir(self.base_dir))
            for entry in entries:
                full_path = os.path.join(self.base_dir, entry)
                if os.path.isdir(full_path) and entry != '__pycache__':
                    self.tree_items.append({
                        'type': 'project',
                        'name': entry,
                        'path': full_path,
                        'depth': 0,
                    })
        except PermissionError:
            pass

    def _scan_events(self):
        """Scan the project's events/ folder (api/{project}/events/)."""
        project_root = os.path.join(self.base_dir, self.current_project)
        events_dir = os.path.join(project_root, "events")
        if os.path.exists(events_dir):
            try:
                self._add_items(events_dir, depth=0)
            except PermissionError:
                pass

    def _add_items(self, path, depth=0):
        """Recursively scan and add items"""
        try:
            entries = sorted(os.listdir(path))

            for entry in entries:
                if entry.startswith('.') or entry == '__pycache__':
                    continue

                full_path = os.path.join(path, entry)

                if os.path.isdir(full_path):
                    is_expanded = full_path in self.expanded_folders
                    self.tree_items.append({
                        'type': 'folder',
                        'name': entry,
                        'path': full_path,
                        'depth': depth,
                        'expanded': is_expanded
                    })

                    if is_expanded:
                        self._add_items(full_path, depth + 1)

                elif entry.endswith('.json'):
                    try:
                        d = json.loads(open(full_path, encoding="utf-8-sig").read())
                        if d.get("_invoke_skip"):
                            continue
                    except (json.JSONDecodeError, OSError):
                        pass
                    self.tree_items.append({
                        'type': 'file',
                        'name': entry,
                        'path': full_path,
                        'depth': depth,
                    })
        except PermissionError:
            pass

    def clear_screen(self):
        """Clear terminal"""
        os.system('cls' if os.name == 'nt' else 'clear')

    def display_tree(self):
        """Display tree view"""
        self.clear_screen()

        SEP = "-" * 60

        if self.current_view == "projects":
            title = "📂 Projects"
        else:
            title = f"📂 {self.current_project} / events"

        print(f"\n  {title}")
        print(f"  {SEP}\n")

        if not self.tree_items:
            print("  (empty)\n")
        else:
            for i, item in enumerate(self.tree_items):
                indent = "  " * item['depth']
                prefix = "➤ " if i == self.selected_index else "  "

                if item['type'] == 'project':
                    display_name = f"📁 {item['name']}"
                elif item['type'] == 'folder':
                    arrow = "▼" if item['expanded'] else "▶"
                    display_name = f"{arrow} 📁 {item['name']}"
                else:  # file
                    display_name = f"📄 {item['name']}"

                line = f"{prefix}{indent}{display_name}"

                if i == self.selected_index:
                    print(f"  \033[92m{line}\033[0m")
                else:
                    print(f"  {line}")

        print(f"\n  {SEP}")
        print("  ↑↓ Navigate  |  Enter Select  |  Esc Back  |  Ctrl+C Exit\n")

    def get_key(self):
        """Get single key press (cross-platform)"""
        try:
            if os.name == 'nt':
                import msvcrt
                key = msvcrt.getch()
                if key == b'\xe0':
                    key = msvcrt.getch()
                    if key == b'H':
                        return 'UP'
                    elif key == b'P':
                        return 'DOWN'
                elif key == b'\r':
                    return 'ENTER'
                elif key == b'\x1b':
                    return 'ESC'
                elif key in (b'l', b'L'):
                    return 'L'
            else:
                import termios
                import tty

                fd = sys.stdin.fileno()
                old_settings = termios.tcgetattr(fd)
                try:
                    tty.setraw(fd)
                    ch = sys.stdin.read(1)
                    if ch == '\x1b':
                        try:
                            next_ch = sys.stdin.read(1)
                            if next_ch == '[':
                                arrow = sys.stdin.read(1)
                                if arrow == 'A':
                                    return 'UP'
                                elif arrow == 'B':
                                    return 'DOWN'
                            else:
                                return 'ESC'
                        except:
                            return 'ESC'
                    elif ch == '\r':
                        return 'ENTER'
                    elif ch.lower() == 'l':
                        return 'L'
                finally:
                    termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        except Exception:
            pass
        return None

    def navigate(self):
        """Main navigation loop"""
        while True:
            self.display_tree()

            key = self.get_key()

            if key == 'UP':
                self.selected_index = max(0, self.selected_index - 1)

            elif key == 'DOWN':
                self.selected_index = min(len(self.tree_items) - 1, self.selected_index + 1)

            elif key == 'ENTER':
                if not self.tree_items:
                    continue

                item = self.tree_items[self.selected_index]

                if item['type'] == 'project':
                    # Enter project → go to events
                    self.current_project = item['name']
                    self.current_view = "events"
                    self.expanded_folders = set()
                    self.selected_index = 0
                    self.build_tree()

                elif item['type'] == 'folder':
                    # Toggle folder
                    if item['path'] in self.expanded_folders:
                        self.expanded_folders.discard(item['path'])
                    else:
                        self.expanded_folders.add(item['path'])
                    self.selected_index = 0
                    self.build_tree()

                elif item['type'] == 'file':
                    # Run lambda
                    self.invoke_lambda(item['path'], item['name'])

            elif key == 'ESC':
                if self.current_view == "events":
                    # Back to projects
                    self.current_view = "projects"
                    self.current_project = None
                    self.expanded_folders = set()
                    self.selected_index = 0
                    self.build_tree()
                else:
                    self.exit_app()

    def _get_lambda_id(self, event_file):
        """Derive the CDK construct id from the event file.

        If the event JSON contains a top-level "_lambda_id" key, that value is
        used directly. Otherwise, falls back to path-based derivation:
        api/{project}/events/{event}.json -> {Pascal(project)}Function
        """
        def to_pascal(s):
            return "".join(w.capitalize() for w in s.replace("-", "_").split("_"))

        try:
            data = json.loads(open(event_file, encoding="utf-8-sig").read())
            if "_lambda_id" in data:
                return data["_lambda_id"]
        except (json.JSONDecodeError, OSError):
            pass

        return f"{to_pascal(self.current_project)}Function"

    def _find_lambda_template(self, lambda_id):
        """Locate which CFN template defines this Lambda logical ID.

        The root template (`{ROOT_STACK_NAME}.template.json`) holds top-level
        Lambdas (e.g. HelloWorldFunction) directly, and
        `AWS::CloudFormation::Stack` placeholders for nested stacks (e.g.
        MyBooksStack, holding BookFunction). Scans both the root and any
        `*.nested.template.json` for a matching `AWS::Lambda::Function`
        resource and returns its template path.
        """
        root_template = os.path.join("cdk.out", f"{ROOT_STACK_NAME}.template.json")

        if self._lambda_template_index is None:
            index = {}
            templates = [root_template] + glob.glob(os.path.join("cdk.out", "*.nested.template.json"))
            for path in templates:
                try:
                    data = json.loads(open(path, encoding="utf-8").read())
                except (json.JSONDecodeError, OSError):
                    continue
                for resource_id, resource in data.get("Resources", {}).items():
                    if resource.get("Type") == "AWS::Lambda::Function":
                        index[resource_id] = path
            self._lambda_template_index = index
            self._build_nested_stack_id_index()

        if lambda_id in self._lambda_template_index:
            return self._lambda_template_index[lambda_id]

        # sam matches by construct path (e.g. "BookFunction"), but the
        # underlying CFN logical ID carries CDK's hash suffix and, for
        # Lambdas nested inside a plain Construct (not a NestedStack), a
        # parent-construct prefix too (e.g. "MyHelloWorldStackHelloWorldFunctionAE979BF1")
        # — match by substring as a fallback.
        for resource_id, path in self._lambda_template_index.items():
            if lambda_id in resource_id:
                return path

        return root_template

    def _resolve_logical_id(self, lambda_id):
        """Resolve the bare construct id to the real hashed CFN logical ID.

        sam local invoke normally detects the function id via `aws:cdk:path`
        metadata, but that detection can break on nested-stack templates, so
        it falls back to exact logical-id matching only — the bare construct
        id (no hash suffix) never matches. Look the real id up from the same
        index `_find_lambda_template` builds.
        """
        if lambda_id in self._lambda_template_index:
            return lambda_id

        for resource_id in self._lambda_template_index:
            if lambda_id in resource_id:
                return resource_id

        return lambda_id

    def _build_nested_stack_id_index(self):
        """Builds _nested_stack_id_index: absolute template_path -> nested_stack_logical_id.

        Read from the root template — every AWS::CloudFormation::Stack resource there
        carries an aws:asset:path metadata that points to the nested template file.
        """
        root_template = os.path.join("cdk.out", f"{ROOT_STACK_NAME}.template.json")
        index = {}
        try:
            data = json.loads(open(root_template, encoding="utf-8").read())
            for stack_id, resource in data.get("Resources", {}).items():
                if resource.get("Type") == "AWS::CloudFormation::Stack":
                    asset_path = resource.get("Metadata", {}).get("aws:asset:path", "")
                    if asset_path:
                        full_path = os.path.abspath(os.path.join("cdk.out", asset_path))
                        index[full_path] = stack_id
        except (json.JSONDecodeError, OSError):
            pass
        self._nested_stack_id_index = index

    def _get_nested_stack_logical_id(self, template_path):
        """Return the root-stack logical ID for a nested template path, or None."""
        if self._nested_stack_id_index is None:
            self._build_nested_stack_id_index()
        return self._nested_stack_id_index.get(os.path.abspath(template_path))

    def _resolve_shared_layer_arn(self):
        """Resolve the deployed SharedLayer ARN via aws lambda list-layer-versions.

        Cached per session. Works even if the stack has never been deployed —
        used as the fallback when CloudFormation parameter resolution fails.
        """
        if self._shared_layer_arn_cache is not None:
            return self._shared_layer_arn_cache
        cmd = (
            'aws lambda list-layer-versions --layer-name BookStoreSharedLayer '
            '--profile {profile} --region {region} '
            '--query "LayerVersions[0].LayerVersionArn" --output text'
        ).format(profile=AWS_PROFILE, region=AWS_REGION)
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        arn = result.stdout.strip()
        if result.returncode != 0 or not arn or arn == "None":
            return None
        self._shared_layer_arn_cache = arn
        return arn

    def _resolve_parameter_overrides(self, template_path):
        """Resolve --parameter-overrides for a nested template.

        Reads the template's Parameters section and resolves the SharedLayer
        ARN via aws lambda list-layer-versions. Returns [] for the root
        template (no Parameters section to satisfy).
        """
        try:
            data = json.loads(open(template_path, encoding="utf-8").read())
        except (json.JSONDecodeError, OSError):
            return []

        overrides = []
        for param_name in data.get("Parameters", {}):
            if "SharedLayer" in param_name:
                arn = self._resolve_shared_layer_arn()
                if arn:
                    overrides.append(f"{param_name}={arn}")
        return overrides

    def _find_lambda_code_path(self, template_path, resolved_id):
        """Get the local source directory for a Lambda from its aws:asset:path metadata."""
        try:
            data = json.loads(open(template_path, encoding="utf-8").read())
        except (json.JSONDecodeError, OSError):
            return None
        resource = data.get("Resources", {}).get(resolved_id, {})
        if resource.get("Type") == "AWS::Lambda::Function":
            asset_path = resource.get("Metadata", {}).get("aws:asset:path")
            if asset_path:
                return os.path.join(os.path.dirname(template_path), asset_path)
        return None

    def _find_local_shared_path(self):
        """Return the local shared/ package directory (source or layer asset)."""
        source = os.path.join("shared", "python", "shared")
        if os.path.isdir(source):
            return source
        root_template = os.path.join("cdk.out", f"{ROOT_STACK_NAME}.template.json")
        try:
            data = json.loads(open(root_template, encoding="utf-8").read())
        except (json.JSONDecodeError, OSError):
            return None
        for resource in data.get("Resources", {}).values():
            if resource.get("Type") == "AWS::Lambda::LayerVersion":
                asset_path = resource.get("Metadata", {}).get("aws:asset:path", "")
                candidate = os.path.join(asset_path, "python", "shared")
                if os.path.isdir(candidate):
                    return candidate
        return None

    def _find_layer_python_dir(self):
        """Return the built layer's python/ dir (shared + pip dependencies) from cdk.out, or None."""
        root_template = os.path.join("cdk.out", f"{ROOT_STACK_NAME}.template.json")
        try:
            data = json.loads(open(root_template, encoding="utf-8").read())
        except (json.JSONDecodeError, OSError):
            return None
        for resource in data.get("Resources", {}).values():
            if resource.get("Type") == "AWS::Lambda::LayerVersion":
                asset_path = resource.get("Metadata", {}).get("aws:asset:path", "")
                candidate = os.path.join("cdk.out", asset_path, "python")
                if os.path.isdir(candidate):
                    return candidate
        return None

    @staticmethod
    def _dir_mtime(path):
        """Latest mtime (seconds) of any file under path — used as a cache-bust key."""
        latest = 0
        try:
            for root, _, files in os.walk(path):
                for f in files:
                    try:
                        t = os.path.getmtime(os.path.join(root, f))
                        if t > latest:
                            latest = t
                    except OSError:
                        pass
        except OSError:
            pass
        return latest

    def _ensure_merged_dir(self, code_path, shared_path):
        """Create (or reuse) a temp dir = Lambda code + local shared/ package overlaid.

        Placing shared/ inside the Lambda code directory means Python finds it at
        /var/task/shared/ before the deployed layer's /opt/python/shared/, so the
        locally-built shared package always wins regardless of what layer version is
        deployed to AWS.

        The cache key includes source mtimes so any file edit triggers a rebuild.
        """
        mtime_key = (
            self._dir_mtime(code_path) if code_path else 0,
            self._dir_mtime(shared_path) if shared_path else 0,
        )
        key = (code_path, shared_path, mtime_key)
        existing = self._merged_dir_cache.get(key)
        if existing and os.path.isdir(existing):
            return existing

        temp_dir = tempfile.mkdtemp(prefix="books-store-local-")

        if code_path and os.path.isdir(code_path):
            for item in os.listdir(code_path):
                src = os.path.join(code_path, item)
                dst = os.path.join(temp_dir, item)
                (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)

        if shared_path and os.path.isdir(shared_path):
            dst = os.path.join(temp_dir, "shared")
            if os.path.exists(dst):
                shutil.rmtree(dst)
            shutil.copytree(shared_path, dst)
            # Third-party deps (mysql, protobuf, ...) come from the layer built by `cdk synth`;
            # fall back to the folder next to shared/ if the layer asset is missing
            python_dir = self._find_layer_python_dir() or os.path.dirname(shared_path)
            skip = {"shared", "__pycache__", "__init__.py", "requirements.txt"}
            for item in os.listdir(python_dir):
                if item in skip:
                    continue
                src = os.path.join(python_dir, item)
                dst_item = os.path.join(temp_dir, item)
                if os.path.exists(dst_item):
                    continue
                if os.path.isdir(src):
                    shutil.copytree(src, dst_item)
                else:
                    shutil.copy2(src, dst_item)

        self._merged_dir_cache[key] = temp_dir
        return temp_dir

    def _build_local_template(self, template_path, merged_dir, extra_env=None):
        """Return a patched template path where every Lambda's aws:asset:path points
        to the merged local directory, and the Layers property is dropped.

        The shared/ package is already overlaid straight into the merged code dir
        (see _ensure_merged_dir), so the layer isn't needed for local invoke — and
        dropping it means local invoke works even before the stack/layer has ever
        been deployed (no SharedLayer ARN to resolve).

        extra_env: optional dict of extra env vars to inject into every Lambda
        (used to forward DB_HOST_OVERRIDE so the Lambda container reaches the
        host machine's MySQL instance).
        """
        try:
            data = json.loads(open(template_path, encoding="utf-8").read())
        except (json.JSONDecodeError, OSError):
            return template_path

        local_path = merged_dir.replace("\\", "/")
        for resource in data.get("Resources", {}).values():
            if resource.get("Type") == "AWS::Lambda::Function":
                resource.setdefault("Metadata", {})["aws:asset:path"] = local_path
                properties = resource.setdefault("Properties", {})
                properties.pop("Layers", None)
                properties["Timeout"] = 30
                if extra_env:
                    (properties
                        .setdefault("Environment", {})
                        .setdefault("Variables", {})
                        .update(extra_env))

        tf = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", prefix="books-store-local-tmpl-",
            delete=False, encoding="utf-8",
        )
        json.dump(data, tf, indent=1)
        tf.close()

        return tf.name

    def _check_key_nonblocking(self):
        """Return a pressed key without blocking, or None."""
        try:
            if os.name == 'nt':
                import msvcrt
                if msvcrt.kbhit():
                    k = msvcrt.getch()
                    if k in (b'l', b'L'):
                        return 'L'
            else:
                import select, tty, termios
                fd = sys.stdin.fileno()
                old = termios.tcgetattr(fd)
                try:
                    tty.setraw(fd)
                    if select.select([sys.stdin], [], [], 0)[0]:
                        ch = sys.stdin.read(1)
                        if ch.lower() == 'l':
                            return 'L'
                finally:
                    termios.tcsetattr(fd, termios.TCSADRAIN, old)
        except Exception:
            pass
        return None

    def invoke_lambda(self, event_file, event_name):
        """Run SAM local invoke: animated spinner with live logs, then show response body."""
        lambda_id = self._get_lambda_id(event_file)
        if not isinstance(lambda_id, str) or not re.fullmatch(r"[A-Za-z0-9]+", lambda_id):
            raise ValueError("Lambda ID must contain only letters and numbers")
        template_path = self._find_lambda_template(lambda_id)
        resolved_id = self._resolve_logical_id(lambda_id)

        extra_env = {
            "DB_HOST": _DB_HOST_OVERRIDE,
            "DB_PORT": "3306",
            "DB_USER": os.environ["DB_USER"],
            "DB_PASSWORD": os.environ["DB_PASSWORD"],
            "DB_DATABASE": os.environ["DB_NAME"],
        }

        # Overlay local shared/ package so the current source wins over the deployed layer.
        code_path = self._find_lambda_code_path(template_path, resolved_id)
        shared_path = self._find_local_shared_path()
        if code_path and shared_path:
            merged_dir = self._ensure_merged_dir(code_path, shared_path)
            effective_template = self._build_local_template(
                template_path, merged_dir, extra_env=extra_env
            )
        else:
            effective_template = template_path

        # Resolve all cross-stack parameters (e.g. SharedLayer ARN) if any.
        overrides = self._resolve_parameter_overrides(template_path)

        cmd = "sam local invoke {} -t {} -e {} --profile {}".format(
            resolved_id,
            effective_template.replace(os.sep, "/"),
            event_file,
            AWS_PROFILE,
        )
        if overrides:
            cmd += ' --parameter-overrides "{}"'.format(" ".join(overrides))

        log_lines = []
        stdout_buf = []
        outcome = {'returncode': None}
        done = threading.Event()
        show_logs = [True]

        def run():
            process = subprocess.Popen(
                cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )

            def read_stderr():
                for line in process.stderr:
                    log_lines.append(line.rstrip())

            t = threading.Thread(target=read_stderr, daemon=True)
            t.start()
            stdout_buf.append(process.stdout.read())
            process.wait()
            t.join()
            outcome['returncode'] = process.returncode
            done.set()

        threading.Thread(target=run, daemon=True).start()

        frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        sep = "-" * 60
        i = 0
        first_frame = True

        # Hide cursor to avoid it jumping around during redraws
        print("\033[?25l", end="", flush=True)
        try:
            while not done.is_set():
                if self._check_key_nonblocking() == 'L':
                    show_logs[0] = not show_logs[0]

                if first_frame:
                    self.clear_screen()
                    first_frame = False
                else:
                    # Move cursor to top-left and overwrite — no blank flash
                    print("\033[H", end="", flush=True)

                spinner = f"\033[96m{frames[i % len(frames)]}\033[0m"
                print(f"\n  {spinner}  \033[93m{lambda_id}\033[0m\n")
                print(f"  {sep}")
                toggle = "\033[90mhide logs\033[0m" if show_logs[0] else "\033[90mshow logs\033[0m"
                print(f"  L → {toggle}\n")

                if show_logs[0] and log_lines:
                    for line in log_lines[-20:]:
                        print(f"  \033[90m{line}\033[0m")

                # Clear any leftover content below current cursor position
                print("\033[J", end="", flush=True)

                i += 1
                time.sleep(0.1)
        finally:
            print("\033[?25h", end="", flush=True)  # Always restore cursor

        rel_path = os.path.relpath(event_file, self.base_dir).replace("\\", "/")

        # For designated large-response events, write output to a JSON file instead of printing
        raw_stdout = stdout_buf[0] if stdout_buf else ""
        output_file = self._write_response_file(event_file, raw_stdout)

        self.clear_screen()
        print(f"\n  \033[90m{rel_path}\033[0m")
        print(f"  {sep}\n")

        if output_file:
            print(f"  \033[92m✓ Response written to:\033[0m")
            print(f"  \033[96m{output_file}\033[0m\n")
        else:
            self._print_response_body(raw_stdout)

        print(f"\n  {sep}")
        print("  Enter → back  |  L → show logs\n")

        while True:
            key = self.get_key()
            if key in ('ENTER', 'ESC'):
                break
            if key == 'L':
                self.clear_screen()
                print("\n  Lambda logs:\n")
                for line in log_lines:
                    print(f"  \033[90m{line}\033[0m")
                input("\n  Press Enter to continue...")
                break

    def invoke_event_payload(self, project, event):
        """Invoke an in-memory event payload through SAM local and return its output."""
        self.current_project = project
        event_file = None
        generated_template = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", prefix="local-ui-event-",
                delete=False, encoding="utf-8",
            ) as event_temp:
                json.dump(event, event_temp, indent=2)
                event_file = event_temp.name

            lambda_id = self._get_lambda_id(event_file)
            if not isinstance(lambda_id, str) or not re.fullmatch(r"[A-Za-z0-9]+", lambda_id):
                raise ValueError("Lambda ID must contain only letters and numbers")
            template_path = self._find_lambda_template(lambda_id)
            resolved_id = self._resolve_logical_id(lambda_id)
            extra_env = {
                "DB_HOST": _DB_HOST_OVERRIDE,
                "DB_PORT": os.environ.get("DB_PORT", "3306"),
                "DB_USER": os.environ.get("DB_USER", ""),
                "DB_PASSWORD": os.environ.get("DB_PASSWORD", ""),
                "DB_DATABASE": os.environ.get("DB_NAME", ""),
            }

            code_path = self._find_lambda_code_path(template_path, resolved_id)
            shared_path = self._find_local_shared_path()
            if code_path and shared_path:
                merged_dir = self._ensure_merged_dir(code_path, shared_path)
                generated_template = self._build_local_template(
                    template_path, merged_dir, extra_env=extra_env
                )
            else:
                generated_template = template_path

            command = [
                "sam", "local", "invoke", resolved_id,
                "-t", generated_template.replace(os.sep, "/"),
                "-e", event_file,
                "--profile", AWS_PROFILE,
            ]
            overrides = self._resolve_parameter_overrides(template_path)
            if overrides:
                command.extend(["--parameter-overrides", " ".join(overrides)])

            result = subprocess.run(
                command,
                cwd=os.path.dirname(os.path.abspath(__file__)),
                capture_output=True,
                text=True,
                timeout=180,
                shell=os.name == "nt",
            )
            return {
                "lambda_id": lambda_id,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
        finally:
            for path in (event_file, generated_template):
                if path and path != locals().get("template_path"):
                    try:
                        os.unlink(path)
                    except OSError:
                        pass

    def _write_response_file(self, event_file: str, raw: str) -> str | None:
        """Write the Lambda response to a .output.json file if the event requests it.

        Triggered when the event JSON contains "_write_output": true.
        Output is written next to the event file with the same name but
        suffixed with .output.json (e.g. test_beneficiary.output.json).

        Returns the output file path if written, None otherwise.
        """
        try:
            event_data = json.loads(open(event_file, encoding="utf-8-sig").read())
            if not event_data.get("_write_output"):
                return None

            brace = raw.find("{")
            json_str = raw[brace:] if brace != -1 else raw
            response = json.loads(json_str)
            body = response.get("body", raw)
            if isinstance(body, str):
                body = json.loads(body)

            output_dir = os.path.join(os.path.dirname(event_file), "output")
            os.makedirs(output_dir, exist_ok=True)
            base = os.path.splitext(os.path.basename(event_file))[0]
            output_path = os.path.join(output_dir, f"{base}.output.json")
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(body, f, indent=2, ensure_ascii=False)
            return output_path
        except Exception:
            return None

    def _print_response_body(self, raw):
        """Extract and pretty-print only the body from a Lambda/API Gateway response.

        For report preview responses (contain 'columns' + 'rows'), prints the
        columns list and a row count instead of dumping all rows.
        """
        try:
            # SAM may prepend non-JSON lines (e.g. "Downloading arn:aws:...") to stdout.
            # Slice from the first '{' so json.loads always gets valid JSON.
            brace = raw.find("{")
            json_str = raw[brace:] if brace != -1 else raw
            response = json.loads(json_str)
            body = response.get("body", raw)
            if isinstance(body, str):
                body = json.loads(body)

            # Unwrap standard API envelope: {"success": true, "data": {...}}
            if isinstance(body, dict) and "data" in body:
                body = body["data"]

            # Report preview shortcut — show columns + count, skip rows
            if isinstance(body, dict) and "columns" in body and "rows" in body:
                columns = body["columns"]
                row_count = body.get("count", len(body["rows"]))
                filter_id = body.get("filter_id", "-")

                print(f"  filter_id : {filter_id}")
                print(f"  row count : {row_count}")
                print(f"  columns   : {len(columns)}\n")
                for col in columns:
                    print(f"    • {col}")
                return

            for line in json.dumps(body, indent=2, ensure_ascii=False).splitlines():
                print(f"  {line}")
        except (json.JSONDecodeError, AttributeError):
            if raw.strip():
                print(f"  {raw.strip()}")

    def exit_app(self):
        """Exit application"""
        self.clear_screen()
        print("\n  👋 Goodbye!\n")
        sys.exit(0)


def main():
    base_dir = "api"

    if not os.path.exists(base_dir):
        print(f"❌ Error: {base_dir} directory not found")
        sys.exit(1)

    try:
        navigator = EventsNavigator(base_dir)
        navigator.navigate()
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
