"""M7 InputBinder：把测试用例输入绑定为入口参数。

严格遵循文档支持范围：参数名绑定、位置-only、尾部默认值、LeetCode 类方法
（跳过 self）。keyword-only、``*args``、``**kwargs``、stdin、缺必需参数、多余
参数一律明确 unsupported/ERROR，不猜测绑定结果。
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Any


class InputBinderError(ValueError):
    """绑定失败：明确不支持或参数错误，绝不猜测。"""


@dataclass(frozen=True)
class Param:
    name: str
    kind: str  # positional | positional_only | keyword_only | var_positional | var_keyword
    has_default: bool = False


@dataclass
class FunctionSignature:
    name: str
    entry_point: str
    source_style: str
    params: list[Param] = field(default_factory=list)
    has_varargs: bool = False
    has_varkw: bool = False

    @property
    def positional_params(self) -> list[Param]:
        return [p for p in self.params if p.kind in {"positional", "positional_only"}]

    @property
    def keyword_only_params(self) -> list[Param]:
        return [p for p in self.params if p.kind == "keyword_only"]


@dataclass
class BindResult:
    ordered_args: list[Any]
    ignored_self: bool
    unsupported_reason: str | None = None
    binding: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.unsupported_reason is None


class InputBinder:
    def extract_signature(self, source: str, source_style: str) -> FunctionSignature:
        tree = ast.parse(source, filename="user_solution.py")
        func = self._resolve_function(tree, source_style)
        if func is None:
            raise InputBinderError(
                f"找不到入口{'函数' if source_style == 'function' else '类方法'}（source_style={source_style}）"
            )
        params: list[Param] = []
        args = func.args
        for arg in args.posonlyargs:
            params.append(Param(arg.arg, "positional_only"))
        for arg in args.args:
            params.append(Param(arg.arg, "positional"))
        # defaults 只对齐到最右侧的位置参数（含 positional-only）。
        defaults = list(args.defaults)
        positional = [p for p in params if p.kind in {"positional", "positional_only"}]
        if defaults:
            for param in positional[-len(defaults):]:
                # 冻结的 dataclass，需要重建。
                params[params.index(param)] = Param(param.name, param.kind, has_default=True)
        for arg in args.kwonlyargs:
            params.append(Param(arg.arg, "keyword_only"))
        has_varargs = args.vararg is not None
        has_varkw = args.kwarg is not None
        if has_varargs:
            params.append(Param(args.vararg.arg, "var_positional"))
        if has_varkw:
            params.append(Param(args.kwarg.arg, "var_keyword"))

        entry_point = self._entry_point(source_style, tree)
        return FunctionSignature(
            name=func.name,
            entry_point=entry_point,
            source_style=source_style,
            params=params,
            has_varargs=has_varargs,
            has_varkw=has_varkw,
        )

    def bind(
        self,
        input_data: dict[str, Any],
        signature: FunctionSignature,
        *,
        mode: str = "by_name",
        ordered_source_keys: list[str] | None = None,
    ) -> BindResult:
        ignored_self = False
        if signature.has_varargs:
            return self._unsupported("*args 参数不支持", ignored_self)
        if signature.has_varkw:
            return self._unsupported("**kwargs 参数不支持", ignored_self)
        if signature.keyword_only_params:
            return self._unsupported("keyword-only 参数不支持（M1 执行入口不暴露 kwargs）", ignored_self)

        # LeetCode 类方法：跳过 self。
        params = list(signature.positional_params)
        if signature.source_style == "leetcode_class" and params and params[0].name in {"self", "cls"}:
            params = params[1:]
            ignored_self = True

        if mode == "by_name":
            ordered_args, reason = self._bind_by_name(input_data, params)
        elif mode == "by_position":
            ordered_args, reason = self._bind_by_position(input_data, params, ordered_source_keys)
        else:
            return self._unsupported(f"未知绑定模式：{mode!r}", ignored_self)

        binding = {
            "mode": mode,
            "ordered_args": [p.name for p in params],
            "ignored_self": ignored_self,
            "source_style": signature.source_style,
            "unsupported_reason": reason,
        }
        return BindResult(
            ordered_args=ordered_args,
            ignored_self=ignored_self,
            unsupported_reason=reason,
            binding=binding,
        )

    # ------------------------------------------------------------------ helpers
    def _bind_by_name(self, input_data: dict[str, Any], params: list[Param]) -> tuple[list[Any], str | None]:
        provided = set(input_data.keys())
        ordered: list[Any] = []
        for index, param in enumerate(params):
            if param.name in provided:
                ordered.append(input_data[param.name])
            else:
                trailing_missing = all(p.name not in provided for p in params[index:])
                if param.has_default and trailing_missing:
                    break  # 省略尾部默认参数，依赖 Python 默认值。
                if param.has_default:
                    return [], f"中间参数 {param.name!r} 缺省，但后续参数有值；不能用位置参数安全表达"
                return [], f"缺少必需参数：{param.name!r}"
        extra = sorted(provided - {p.name for p in params})
        if extra:
            return [], f"存在多余输入键（无法绑定到任何参数）：{', '.join(extra)}"
        return ordered, None

    def _bind_by_position(
        self,
        input_data: dict[str, Any],
        params: list[Param],
        ordered_source_keys: list[str] | None,
    ) -> tuple[list[Any], str | None]:
        if not ordered_source_keys:
            return [], "by_position 必须由教师显式确认并提供 ordered_source_keys"
        if len(ordered_source_keys) != len(params):
            return [], f"位置绑定数量不一致：期望 {len(params)} 个，收到 {len(ordered_source_keys)} 个"
        ordered: list[Any] = []
        for key in ordered_source_keys:
            if key not in input_data:
                return [], f"位置绑定缺少输入键：{key!r}"
            ordered.append(input_data[key])
        return ordered, None

    def _unsupported(self, reason: str, ignored_self: bool) -> BindResult:
        return BindResult(
            ordered_args=[],
            ignored_self=ignored_self,
            unsupported_reason=reason,
            binding={"unsupported_reason": reason, "ignored_self": ignored_self},
        )

    def _resolve_function(self, tree: ast.Module, source_style: str) -> ast.FunctionDef | None:
        if source_style == "function":
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    return node
            return None
        # leetcode_class：优先 Solution 类的第一个方法。
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == "Solution":
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        return item
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        return item
        return None

    def _entry_point(self, source_style: str, tree: ast.Module) -> str:
        if source_style == "function":
            func = self._resolve_function(tree, "function")
            return func.name if func else ""
        cls_name = "Solution"
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                cls_name = node.name
                break
        func = self._resolve_function(tree, source_style)
        return f"{cls_name}.{func.name}" if func else ""
