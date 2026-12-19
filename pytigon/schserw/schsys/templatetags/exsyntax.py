"""
This module defines custom Django template tags and filters for rendering various UI components and handling dynamic content.

Template Tags:
    - inclusion_tag(file_name): A decorator to create a simple inclusion tag.
    - row_actions(parser, token): Template tag to render row actions in a table.
    - action(context, action, title, icon_name, target, attrs, tag_class, url): Renders an action within the given context.
    - view_row(context, object, title, icon_name, target, attrs, tag_class, url): Renders an action link for viewing an object.
    - get_row(context, title, icon_name, target, attrs, tag_class, url): Renders a get row action template.
    - button(context, title, icon_name, target, attrs, tag_class, url): Renders a button template.
    - new_row(context, title, icon_name, target, attrs, tag_class, url, action): Renders a new row button.
    - new_row_inline(context, title, icon_name, target, attrs, tag_class, url, action): Renders a new row button for inline use.
    - row_related_list(context, table_name, title, filter, icon_name, target, attrs, tag_class, url, action, app, version): Renders a related list button for a given table.
    - list_action(context, action, title, icon_name, target, attrs, tag_class, url, active): Renders a list action button.
    - wiki_button(context, subject, wiki_description, icon_name, target, attrs, tag_class, url): Renders a wiki button.
    - wiki_link(context, subject, wiki_description, attrs, target, url): Renders a wiki link.
    - field(context, form_field, fieldformat, inline): Renders a form field with specified formatting and options.
    - form(parser, token): Template tag to render a form.
    - vert_form(parser, token): Template tag to render a vertical form.
    - inline_form(parser, token): Template tag to render an inline form.
    - col2_form(parser, token): Template tag to render a two-column form.
    - form_item(parser, token): Template tag to render a form item.
    - get_table_row(context, field_or_name, app_name, table_name, search_fields, filter, label, initial, is_get_button, is_new_button, get_target, new_target): Renders a form item with a Select2 widget.
    - frame(context, href, height): Inclusion tag for embedding HTML content from another URL.
    - subform(context, name): Inclusion tag for embedding another HTML form within the current form.
    - require(context, href): Inclusion tag for loading JavaScript modules via RequireJS.
    - module_link(context, href): Inclusion tag for loading JavaScript modules via a HTML import link.
    - jscript_link(context, href): Inclusion tag for loading JavaScript modules via a script tag.
    - css_link(context, href): Inclusion tag for loading CSS modules via a style tag.
    - link(context, href, rel, typ): Inclusion tag for loading static content via a link tag.
    - jscript(context, href): Inclusion tag for loading static JavaScript content via a script tag.
    - component(context, href): Inclusion tag for loading a widget component via a script tag.
    - spec(format): Replace special characters in the given format string for use in Django templates.
    - include_wiki(context, wiki_str, from_wiki_page, path, only_header): Simple tag to include wiki content in the template.
    - markdown2html(context, markdown_str, path, section): Simple tag to convert markdown to HTML in the template.
    - subtemplate(context, template_string): Simple tag to render a subtemplate string in the current context.
    - editable(context, name, title, url): Simple tag to render an editable field in the current context.
    - td_editable(context, name, title): Simple tag to render an editable table cell in the current context.
    - svg_standard_style(context): Inclusion tag to render SVG standard styles in the template.
    - id_num(context, name, sorting): Simple tag to render the id_num column in the table.
    - ok_cancel(context): Inclusion tag to render OK and Cancel buttons in the template.
    - paginator(context): Inclusion tag to render a paginator widget in the template.
    - sorted_column(context, name, description): Inclusion tag to render a sorted column header in the template.
    - comboselect(parser, token): Template tag to render a combo select widget in the template.
    - do_html_widget(parser, token): Template tag to render a HTML widget in the template.
    - to_b64(href): Return content of file as base64 encoded string.
    - icon(context, class_str, width, height): Generate an HTML icon element based on a class string.
    - show_template_name(parser, token): Django template tag that returns the name of the current template.
    - do_tree(parser, token): Template tag to render a tree widget in the template.
    - row_details(parser, token): Template tag to render row details in a table.
    - v_row_details(parser, token): Template tag to render row details in a table.
    - modify(parser, token): Template tag to modify a piece of rendered HTML.
    - show_context(context): Simple tag to show the context of the current template.
"""

import contextlib
import logging
import os
import re
from base64 import b64encode
from functools import lru_cache
import base64

from django import forms, template
from django.conf import settings
from django.forms import CheckboxInput, CheckboxSelectMultiple, FileInput, RadioSelect
from django.template import Context, Template
from django.template.base import Node, TemplateSyntaxError, token_kwargs
from django.template.loader import get_template
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django_select2 import forms as s2forms
from django.core.files.storage import default_storage

from pytigon_lib.schdjangoext.models import TreeModel
from pytigon_lib.schdjangoext.tools import import_model, make_href
from pytigon_lib.schdjangoext.tools import make_href as mhref
from pytigon_lib.schtools.href_action import action_fun, actions_dict, standard_dict
from pytigon_lib.schtools.wiki import wiki_from_str, wikify

logger = logging.getLogger(__name__)

register = template.Library()

# NOTE: this module intentionally does NOT star-import .exsyntax_form or
# .exsyntax_include. It carries its own complete copies of the form and
# inclusion tags, and each of those modules owns a separate
# ``template.Library()``. A ``from ... import *`` here would rebind
# ``register`` to whichever library was imported last, so all three modules
# would share one Library and later registrations would silently shadow
# earlier ones.
#
# What the star imports DID provide was a set of names those modules merely
# re-exported (django.forms widgets, django_select2.forms, TreeModel,
# import_model, make_href). Those are imported explicitly above from their real
# homes. Dropping the star import without replacing them left them undefined
# at render time - e.g. "NameError: name 'CheckboxInput' is not defined".


@lru_cache(maxsize=256)
def _get_row_action_template(template_str):
    """Compile and cache a Django Template from rendered row actions output."""
    return Template(template_str)


## tools


def inclusion_tag(file_name):
    """
    A template tag that renders the given template with the given arguments.

    Use this in your views to define a simple inclusion tag that takes
    context and arbitrary keyword arguments, and renders the given
    template with those arguments.

    :param file_name: The name of the template to render.
    :type file_name: str

    :returns: A decorator that should be applied to a view function.
    :rtype: callable
    """

    def dec(func):
        def func2(context, *argi, **argv):
            ret = func(context, *argi, **argv)
            t = get_template(file_name)
            if hasattr(context, "request"):
                return t.render(ret, context.request)
            else:
                return t.render(ret, None)

        return register.simple_tag(
            takes_context=True, name=getattr(func, "_decorated_function", func).__name__
        )(func2)

    return dec


# row actions


class RowActionNode(Node):
    def __init__(self, nodelist):
        """
        Initializes a RowActionNode with the provided nodelist.

        :param nodelist: The list of nodes that this node will render.
        :type nodelist: django.template.base.NodeList
        """
        self.nodelist = nodelist

    def render(self, context):
        output = self.nodelist.render(context)
        if output.replace("\n", ""):
            t = _get_row_action_template(output)
            output2 = t.render(context).replace("\n", ";")
            t = get_template("widgets/row_actions.html")
            d = actions_dict(context, output2)
            return t.render(d, request=d["request"])
        else:
            return ""


@register.tag
def row_actions(parser, token):
    """
    Template tag to render row actions in a table.

    Example usage::

        {% row_actions %}
            <a href="#">Action 1</a>
            <a href="#">Action 2</a>
        {% endrow_actions %}

    :param nodelist: The list of nodes that this node will render.
    :type nodelist: django.template.base.NodeList
    :return: The rendered template for row actions.
    :rtype: str
    """
    nodelist = parser.parse(("endrow_actions",))
    parser.delete_first_token()
    return RowActionNode(nodelist)


@inclusion_tag("widgets/action.html")
def action(
    context, action, title="", icon_name="", target="", attrs="", tag_class="", url=""
):
    """
    Renders an action within the given context using the specified parameters.

    This template tag includes the "widgets/action.html" template, populating it
    with the provided context and action parameters.

    :param context: The context in which this tag should be rendered.
    :type context: django.template.Context
    :param action: The action to be performed.
    :type action: str
    :param title: The title of the action.
    :type title: str, optional
    :param icon_name: The name of the icon associated with the action.
    :type icon_name: str, optional
    :param target: The target attribute for the action link.
    :type target: str, optional
    :param attrs: Additional attributes for the action tag.
    :type attrs: str, optional
    :param tag_class: CSS class for styling the action tag.
    :type tag_class: str, optional
    :param url: The URL for the action.
    :type url: str, optional

    :return: The rendered action template.
    :rtype: str
    """

    ret = action_fun(context, action, title, icon_name, target, attrs, tag_class, url)
    return ret


# actions


@inclusion_tag("widgets/view_row.html")
def view_row(
    context,
    object,
    title="",
    icon_name="",
    target="popup_info",
    attrs="",
    tag_class="",
    url="",
):
    """
    Renders an action link for viewing an object.

    :param context: The context in which this tag should be rendered.
    :type context: django.template.Context
    :param object: The object to be viewed.
    :type object: object
    :param title: The title of the action.
    :type title: str, optional
    :param icon_name: The name of the icon associated with the action.
    :type icon_name: str, optional
    :param target: The target attribute for the action link.
    :type target: str, optional
    :param attrs: Additional attributes for the action tag.
    :type attrs: str, optional
    :param tag_class: CSS class for styling the action tag.
    :type tag_class: str, optional
    :param url: The URL for the action.
    :type url: str, optional

    :return: The rendered action template.
    :rtype: str
    """
    if url:
        href = url
    else:
        if "version" in context and context["version"]:
            href = "{{tp}}{}/{}/view/?version={}".format(
                context["object"].id,
                context["target"] if context["target"] != "json" else "_",
                context["version"],
            )
        else:
            href = "{{tp}}{}/{}/view/".format(
                context["object"].id,
                context["target"] if context["target"] != "json" else "_",
            )
    ret = action_fun(
        context, "view_row", title, icon_name, target, attrs, tag_class, href
    )
    # if hasattr(object, "get_derived_object"):
    #    object2 = object.get_derived_object()
    #    if hasattr(object2, "str"):
    #        ret["title2"] = str(object2)
    #    else:
    #        ret["title2"] = ("%s(id=" % type(object2).__name__) + str(title) + ")"
    # else:
    if hasattr(object, "str"):
        ret["title2"] = str(object)
    else:
        ret["title2"] = (f"{type(object).__name__}(id=") + str(title) + ")"
    return ret


@inclusion_tag("widgets/get_row.html")
def get_row(context, title="", icon_name="", target="", attrs="", tag_class="", url=""):
    """
    Renders a get row action template.

    :param title: The title for the action.
    :type title: str, optional
    :param icon_name: The icon name for the action.
    :type icon_name: str, optional
    :param target: The target for the action.
    :type target: str, optional
    :param attrs: The attributes for the action.
    :type attrs: str, optional
    :param tag_class: The tag class for the action.
    :type tag_class: str, optional
    :param url: The URL for the action.
    :type url: str, optional

    :return: The rendered action template.
    :rtype: str
    """
    ret = action_fun(context, "get", title, icon_name, target, attrs, tag_class, url)
    ret["id"] = context["object"].id
    ret["text"] = str(context["object"])
    return ret


@inclusion_tag("widgets/button.html")
def button(context, title="", icon_name="", target="", attrs="", tag_class="", url=""):
    """
    Renders a button template.

    :param title: The title for the button.
    :type title: str, optional
    :param icon_name: The icon name for the button.
    :type icon_name: str, optional
    :param target: The target for the button.
    :type target: str, optional
    :param attrs: The attributes for the button.
    :type attrs: str, optional
    :param tag_class: The tag class for the button.
    :type tag_class: str, optional
    :param url: The URL for the button.
    :type url: str, optional

    :return: The rendered button template.
    :rtype: str
    """
    ret = action_fun(context, "button", title, icon_name, target, attrs, tag_class, url)
    return ret


def new_row_base(
    context,
    action="new_row/-",
    title="",
    icon_name="",
    target="",
    attrs="",
    tag_class="",
    url="",
):
    if url and not url.startswith("+"):
        url2 = url
    else:
        if "vtype" in context and context["vtype"] == "tree":
            url2 = "{{tp}}{}/this/{{x1}}/add/".format(context["parent_pk"])
        else:
            url2 = "{tp}{x1}/add/"

        if url:
            url2 += url[1:]

        if action == "new_row/-":
            if (
                "base_filter" in context
                and context["base_filter"]
                and context["base_filter"] != "-"
            ):
                action = "new_row/" + context["base_filter"]
            elif "filter" in context and context["filter"] and context["filter"] != "-":
                action = "new_row/" + context["filter"]

    ret = action_fun(context, action, title, icon_name, target, attrs, tag_class, url2)
    if title and title[0] == "+":
        description = title[1:]
        title = ""
    else:
        description = title
    ret["description"] = description
    return ret


@inclusion_tag("widgets/new_row.html")
def new_row(
    context,
    title="",
    icon_name="",
    target="",
    attrs="",
    tag_class="",
    url="",
    action="new_row/-",
):
    """
    Renders a new row button.

    :param context: The context in which this tag should be rendered.
    :type context: django.template.Context
    :param title: The title of the button.
    :type title: str, optional
    :param icon_name: The name of the icon associated with the button.
    :type icon_name: str, optional
    :param target: The target attribute for the button.
    :type target: str, optional
    :param attrs: Additional attributes for the button.
    :type attrs: str, optional
    :param tag_class: CSS class for styling the button.
    :type tag_class: str, optional
    :param url: The URL for the button.
    :type url: str, optional
    :param action: The action for the button.
    :type action: str, optional

    :return: The rendered button template.
    :rtype: str
    """
    return new_row_base(
        context, action, title, icon_name, target, attrs, tag_class, url
    )


@inclusion_tag("widgets/new_row.html")
def new_row_inline(
    context,
    title="",
    icon_name="",
    target="",
    attrs="",
    tag_class="",
    url="",
    action="new_row-inline/-",
):
    """
    Renders a new row button that can be used as an inline element.

    :param context: The context in which this tag should be rendered.
    :type context: django.template.Context
    :param title: The title of the button.
    :type title: str, optional
    :param icon_name: The name of the icon associated with the button.
    :type icon_name: str, optional
    :param target: The target attribute for the button.
    :type target: str, optional
    :param attrs: Additional attributes for the button.
    :type attrs: str, optional
    :param tag_class: CSS class for styling the button.
    :type tag_class: str, optional
    :param url: The URL for the button.
    :type url: str, optional
    :param action: The action for the button.
    :type action: str, optional

    :return: The rendered button template.
    :rtype: str
    """
    return new_row_base(
        context, action, title, icon_name, target, attrs, tag_class, url
    )


@inclusion_tag("widgets/row_related_list.html")
def row_related_list(
    context,
    table_name,
    title="",
    filter="",
    icon_name="fa fa-lg fa-caret-down",
    target="",
    attrs="",
    tag_class="",
    url="",
    action="field_list",
    app=None,
    version="",
):
    """
    Renders a related list button for a given table.

    :param context: The context in which this tag should be rendered.
    :type context: django.template.Context
    :param table_name: The name of the table to be listed.
    :type table_name: str
    :param title: The title of the button.
    :type title: str, optional
    :param filter: The filter to be used for the list.
    :type filter: str, optional
    :param icon_name: The name of the icon associated with the button.
    :type icon_name: str, optional
    :param target: The target attribute for the button.
    :type target: str, optional
    :param attrs: Additional attributes for the button.
    :type attrs: str, optional
    :param tag_class: CSS class for styling the button.
    :type tag_class: str, optional
    :param url: The URL for the button.
    :type url: str, optional
    :param action: The action for the button.
    :type action: str, optional
    :param app: The application for the table.
    :type app: str, optional
    :param version: The version of the table.
    :type version: str, optional

    :return: The rendered button template.
    :rtype: str
    """
    if app:
        table = table_name
    else:
        app, table = table_name.split("/")
    if url and not url.startswith("+"):
        url2 = url
    else:
        if version:
            version = "__" + version
        if filter != "!":
            if filter.startswith("+") or not filter:
                f = f"{context['app_name']}__{context['table_name']}__{context['object'].id}"
                if filter:
                    filter = f + "__" + filter[1:]
                else:
                    obj = context["object"]
                    if hasattr(obj, "application") and hasattr(obj, "table"):
                        filter = f"{f}__{obj.application}_{obj.table}"
                    else:
                        filter = f + "__default"

            url2 = "{bp}" + f"{app}/table/{table}//{filter}/form{version}/sublist/"
        else:
            url2 = (
                "{bp}"
                + f"{app}/table/{table}/{context['object'].id}/-/form{version}/sublist/"
            )
        if url:
            url2 += url[1:]
    ret = action_fun(context, action, title, icon_name, target, attrs, tag_class, url2)
    return ret


@inclusion_tag("widgets/list_action.html")
def list_action(
    context,
    action,
    title="",
    icon_name="",
    target="_parent",
    attrs="",
    tag_class="",
    url="",
    active=False,
):
    """
    Renders a list action button based on the given context and parameters.

    :param context: The Django template context.
    :type context: dict
    :param action: The action for the button.
    :type action: str
    :param title: The title for the button.
    :type title: str, optional
    :param icon_name: The icon name for the button.
    :type icon_name: str, optional
    :param target: The target for the button.
    :type target: str, optional
    :param attrs: The attributes for the button.
    :type attrs: str, optional
    :param tag_class: The tag class for the button.
    :type tag_class: str, optional
    :param url: The URL for the button (if not provided, a default URL will be generated).
    :type url: str, optional
    :param active: Whether the button should be active or not.
    :type active: bool, optional

    :return: The rendered button template.
    :rtype: str
    """
    if attrs:
        ret = action_fun(
            context,
            action,
            title,
            icon_name,
            target,
            attrs,
            tag_class,
            url if url else f"{{tp}}action/{action}/",
        )
    elif active:
        ret = action_fun(
            context,
            action,
            title,
            icon_name,
            target,
            "data-role='button'",
            "btn btn-light shadow-none no_close no_cancel",
            url if url else f"{{tp}}action/{action}/",
        )
    else:
        ret = action_fun(
            context,
            action,
            title,
            icon_name,
            target,
            "data-role='button'",
            "btn btn-light shadow-none no_ok no_cancel",
            url if url else f"{{tp}}action/{action}/",
        )
    return ret


@inclusion_tag("widgets/wiki_button.html")
def wiki_button(
    context,
    subject,
    wiki_description,
    icon_name="",
    target="_self",
    attrs="",
    tag_class="",
    url="",
):
    """
    Renders a wiki button based on the given context and parameters.

    :param context: The Django template context.
    :type context: dict
    :param subject: The subject for the wiki page.
    :type subject: str
    :param wiki_description: The wiki page description.
    :type wiki_description: str
    :param icon_name: The icon name for the button.
    :type icon_name: str, optional
    :param target: The target for the button.
    :type target: str, optional
    :param attrs: The attributes for the button.
    :type attrs: str, optional
    :param tag_class: The tag class for the button.
    :type tag_class: str, optional
    :param url: The URL for the button (if not provided, a default URL will be generated).
    :type url: str, optional

    :return: The rendered button template.
    :rtype: str
    """
    wiki_name = wiki_from_str(wiki_description)
    wiki_url = f"/schwiki/{subject}/{wiki_name}/view/"
    return action_fun(
        context,
        "wiki",
        wiki_description,
        icon_name,
        target,
        attrs,
        tag_class,
        url if url else wiki_url,
    )


@inclusion_tag("widgets/wiki_link.html")
def wiki_link(context, subject, wiki_description, attrs="", target="_self", url=""):
    """
    Renders a wiki link based on the given context and parameters.

    :param context: The Django template context.
    :type context: dict
    :param subject: The subject for the wiki page.
    :type subject: str
    :param wiki_description: The wiki page description.
    :type wiki_description: str
    :param attrs: The attributes for the link.
    :type attrs: str, optional
    :param target: The target for the link.
    :type target: str, optional
    :param url: The URL for the link (if not provided, a default URL will be generated).
    :type url: str, optional

    :return: The rendered link template.
    :rtype: str
    """
    return wiki_button(context, subject, wiki_description, attrs, target, url)


# form


@inclusion_tag("widgets/field.html")
def field(context, form_field, fieldformat=None, inline=False):
    """
    Renders a form field with specified formatting and options.

    :param context: The Django template context containing the form.
    :type context: dict
    :param form_field: The form field to be rendered, either as a string name or a field instance.
    :type form_field: str or Field
    :param fieldformat: A string specifying the format of the field layout.
                        Format: "label:field/addon_after:addon_before".
                        Example: "12:3:3/12:12:12"
    :type fieldformat: str, optional
    :param inline: Flag indicating if the field should be displayed inline.
    :type inline: bool, optional

    :return: A dictionary containing the rendered field attributes.
    :rtype: dict
    """

    field = context["form"][form_field] if isinstance(form_field, str) else form_field

    label_class = "control-label float-left"
    offset = ""
    form_group_class = f"form-group group_{type(field.field).__name__.lower()}"
    form_group_size_class = " col-sm-12 col-md-12"
    field_class = f"controls float-left {type(field.field).__name__.lower()}"
    placeholder = ""
    show_label = True

    addon_after = ""
    addon_before = ""
    addon_after_class = ""
    addon_before_class = ""

    ff = None
    if fieldformat:
        ff = fieldformat
    else:
        if "formformat" in context:
            ff = context["formformat"]
        if not ff:
            ff = "12:3:3/12:12:12"
    hidden = False

    if ff == "!":
        hidden = True
    else:
        x = ff.split("/", 2)
        if len(x) < 2:
            return {}

        if x[0] == "^":
            form_group_class += " form-floating"
            field_class += " col-12"
            if not placeholder:
                placeholder = field.label
        elif x[0] == "-":
            form_group_class += " label-over-field"
            field_class += " col-12"
        elif not x[0]:
            placeholder = field.label
            show_label = False
            field_class += " col-12"
        else:
            y = [int(pos) for pos in x[0].split(":")]
            if len(y) == 3:
                label_class += f" col-sm-{y[0]} col-md-{y[1]} col-lg-{y[2]}"
                field_class += f" col-sm-{(11 - y[0]) % 12 + 1} col-md-{(11 - y[1]) % 12 + 1} col-lg-{(11 - y[2]) % 12 + 1}"
                offset = f" offset-sm-{y[0] % 12} offset-md-{y[1] % 12} offset-lg-{y[2] % 12}"
            else:
                label_class += f" col-sm-12 col-md-{y[0]}"
                field_class += f" col-sm-12 col-md-{(11 - y[0]) % 12 + 1}"
                offset = f"offset-sm-0 offset-md-{y[0] % 12}"

        if not inline:
            form_group_class += " mb-2"

        if x[1]:
            y = x[1].split(":")
            if len(y) == 3:
                form_group_size_class = f"col-sm-{y[0]} col-md-{y[1]} col-lg-{y[2]}"
            else:
                form_group_size_class = f" col-sm-12 col-md-{y[0]}"
            form_group_class += " " + form_group_size_class

        if len(x) > 2:
            addon = x[2]
            if addon:
                if addon.startswith("(-X)"):
                    addon_after = addon[4:]
                    addon_after_class = "input-group-btn"
                elif addon.startswith("(X-)"):
                    addon_before = addon[4:]
                    addon_before_class = "input-group-btn"
                elif addon.startswith("(-x)"):
                    addon_after = addon[4:]
                    addon_after_class = "input-group-addon"
                elif addon.startswith("(x-)"):
                    addon_before = addon[4:]
                    addon_before_class = "input-group-addon"

        if offset and type(field.field.widget) in (
            CheckboxInput,
            RadioSelect,
            CheckboxSelectMultiple,
            FileInput,
        ):
            field_class += " " + offset

        # if type(field.field.widget) in (CheckboxInput, RadioSelect, CheckboxSelectMultiple):
        #    field.field.widget.attrs["class"] = 'custom-control-input'

    ret = {}
    ret["form"] = context["form"]
    ret["field"] = field
    ret["hidden"] = hidden
    ret["label_class"] = label_class
    ret["form_group_class"] = form_group_class
    ret["form_group_size_class"] = form_group_size_class
    ret["field_class"] = field_class
    ret["placeholder"] = placeholder
    ret["addon_after"] = addon_after
    ret["addon_after_class"] = addon_after_class
    ret["addon_before"] = addon_before
    ret["addon_before_class"] = addon_before_class
    ret["show_label"] = show_label
    ret["standard_web_browser"] = context["standard_web_browser"]
    ret["server_side_validation"] = (
        False
        if "server_side_validation" in context
        and context["server_side_validation"] == False
        else True
    )
    return ret


class Form(Node):
    def __init__(self, nodelist, def_param, param, inline=False):
        self.nodelist = nodelist
        self.def_param = def_param
        self.param = []
        if inline:
            self.inline = 1
        else:
            self.inline = 0
        for pos in param:
            self.param.append(template.Variable(pos))

    def render(self, context):
        output = self.nodelist.render(context).strip()

        form = context["form"]
        fields = []
        if output:
            if "((" in output:
                output_tab = []
                x = output.split("((")
                if x[0]:
                    value = x[0].strip().replace('"', "'").replace(";", "','")
                    if value:
                        output_tab.append(value)
                for item in x[1:]:
                    y = item.split("))")
                    output_tab.append("@" + y[0])
                    if len(y) > 1 and y[1]:
                        value = y[1].strip().replace('"', "'").replace(";", "','")
                        if value:
                            output_tab.append(value)
            else:
                output_tab = (output.replace('"', "'").replace(";", "','"),)

            for item in output_tab:
                if item.startswith("@"):
                    fields.append(item[1:])
                else:
                    for f in item.split(","):
                        x = f.split(":", 1)
                        name = x[0].replace("'", "").strip()
                        if len(x) > 1:
                            p = x[1]
                        elif len(self.param) > 1:
                            p = self.param[1].resolve(context)
                        else:
                            p = self.def_param
                        fields.append([name, p])
        else:
            for field in form:
                p = (
                    self.param[1].resolve(context)
                    if len(self.param) > 1
                    else self.def_param
                )
                fields.append([field.name, p])
        if self.def_param == "^/":
            template_str = "{% load exsyntax %}<div class='d-inline-flex flex-wrap'>"
        else:
            template_str = "{% load exsyntax %}<div class='row'>"
        for field in fields:
            if isinstance(field, str):
                template_str += field
            else:
                template_str += f"{{% field '{field[0]}' '{field[1]}' {self.inline} %}}"
        template_str += "</div>"
        t = Template(template_str)
        return t.render(context)


@register.tag
def form(parser, token):
    """
    Usage:
        {% form form_name "12:3:3/12:12:12" %}
            {% field 'name' 'value' %}
            {% field 'name2' 'value2' %}
        {% endform %}
    """
    parm = token.split_contents()
    nodelist = parser.parse("endform")
    parser.delete_first_token()
    return Form(nodelist, "12:3:3/12:12:12", parm)


@register.tag
def vert_form(parser, token):
    """
    Usage:
        {% vert_form form_name "12:3:3/12:12:12" %}
            {% field 'name' 'value' %}
            {% field 'name2' 'value2' %}
        {% endvert_form %}
    """
    parm = token.split_contents()
    nodelist = parser.parse(("endvert_form",))
    parser.delete_first_token()
    return Form(nodelist, "^/12", parm)


@register.tag
def inline_form(parser, token):
    """
    Usage:
        {% inline_form form_name %}
            {% field 'name' 'value' %}
            {% field 'name2' 'value2' %}
        {% endinline_form %}
    """
    parm = token.split_contents()
    nodelist = parser.parse(("endinline_form",))
    parser.delete_first_token()
    return Form(nodelist, "^/", parm, inline=True)


@register.tag
def col2_form(parser, token):
    """
    Usage:
        {% col2_form form_name %}
            {% field 'name' 'value' %}
            {% field 'name2' 'value2' %}
        {% endcol2_form %}
    """
    parm = token.split_contents()
    nodelist = parser.parse(("endcol2_form",))
    parser.delete_first_token()
    return Form(nodelist, "^/12:6:6", parm)


class FormItemNode(Node):
    def __init__(self, nodelist, field_name, tag):
        self.nodelist = nodelist
        self.field_name = field_name
        self.tag = tag

    def render(self, context):
        x = self.nodelist.render(context)
        if "|" in x:
            pos = x.find("|")
            title = x[:pos].strip()
            content = x[pos + 1 :]
        else:
            title = context["form"][self.field_name].label
            content = x

        if not content:
            content = str(context["form"][self.field_name])

        if self.tag:
            elem0 = f""" <{self.tag} class="{self.field_name} form-control" name="{self.field_name}" id="id_{self.field_name}"> """
            elem1 = f"</{self.tag}>"
        else:
            elem0 = ""
            elem1 = ""

        ret = f"""
            <div id="div_id_{self.field_name}" class="form-group">
                <label for="id_{self.field_name}" class="control-label">{title}</label>
                <div class="controls">{elem0}{content}{elem1}</div>
            </div>
        """

        return ret


@register.tag
def form_item(parser, token):
    """
    Django template tag to render a form item with specified field name and tag.

    :param parser: The template parser.
    :type parser: django.template.Parser
    :param token: The token containing tag contents.
    :type token: django.template.Token
    :return: A FormItemNode representing the form item.
    :rtype: FormItemNode
    """

    field_name = token.contents[10:]
    tag = None
    if "." in field_name:
        tmp = field_name.split(".")
        tag = tmp[1]
        field_name = tmp[0]
    nodelist = parser.parse(("endform_item",))
    parser.delete_first_token()
    return FormItemNode(nodelist, field_name, tag)


@inclusion_tag("widgets/get_table_row.html")
def get_table_row(
    context,
    field_or_name,
    app_name=None,
    table_name=None,
    search_fields=None,
    filter=None,
    label=None,
    initial=None,
    is_get_button=True,
    is_new_button=False,
    get_target="popup_edit",
    new_target="inline",
):
    """
    Django template tag to render a form item with a Select2 widget.

    :param context: The template context.
    :type context: django.template.Context
    :param field_or_name: The field name or a form field object.
    :param app_name: Optional application name.
    :type app_name: str
    :param table_name: Optional table name.
    :type table_name: str
    :param search_fields: Optional search fields.
    :type search_fields: str or list
    :param filter: Optional filter value.
    :type filter: str
    :param label: Optional label.
    :type label: str
    :param initial: Optional initial value.
    :type initial: str or object
    :param is_get_button: Optional flag to show or hide the get button.
    :type is_get_button: bool
    :param is_new_button: Optional flag to show or hide the new button.
    :type is_new_button: bool
    :param get_target: Optional target for the get button.
    :type get_target: str
    :param new_target: Optional target for the new button.
    :type new_target: str
    :return: A dictionary containing the form, field, formformat, href1 and href2.
    :rtype: dict
    """
    if isinstance(field_or_name, str):
        model = import_model(app_name, table_name)
        _name = field_or_name
        _app_name = app_name
        _table_name = table_name
        _initial = initial
        _label = label if label else table_name
        _queryset = None
        _search_fields = search_fields
    else:
        _queryset = field_or_name.field.queryset
        model = _queryset.model
        _name = field_or_name.name
        _app_name = app_name if app_name else _queryset.model._meta.app_label
        _table_name = table_name if table_name else _queryset.model._meta.object_name
        _initial = initial if initial else field_or_name.initial
        _label = label if label else field_or_name.label
        if search_fields:
            _search_fields = search_fields
        else:
            if hasattr(field_or_name, "search_fields"):
                _search_fields = field_or_name.search_fields
            else:
                _search_fields = "name__icontains"

    formformat = context["formformat"] if "formformat" in context else "12:3:3/12:12:12"

    if TreeModel in model.__bases__:
        if filter:
            href1 = make_href(
                f"/{_app_name}/table/{_table_name}/{filter}/0/form/gettree/"
            )
            href2 = make_href(f"/{_app_name}/table/{_table_name}/-/add/")
        else:
            href1 = make_href(f"/{_app_name}/table/{_table_name}/0/form/gettree/")
            href2 = make_href(f"/{_app_name}/table/{_table_name}/-/add/")
    else:
        _filter = filter if filter else "-"
        href1 = make_href(f"/{_app_name}/table/{_table_name}/{_filter}/form/get/")
        href2 = make_href(f"/{_app_name}/table/{_table_name}/{_filter}/add/")

    class _Form(forms.Form):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.fields[_name] = forms.ChoiceField(
                widget=s2forms.ModelSelect2Widget(
                    model=model,
                    search_fields=[
                        _search_fields,
                    ],
                    queryset=_queryset,
                    attrs={"href1": href1, "href2": href2},
                ),
            )

    form = _Form(initial={_name: _initial})
    return {
        "form": form,
        "field": form[_name],
        "formformat": formformat,
        "href1": href1,
        "href2": href2,
    }


##  include


@inclusion_tag("widgets/frame.html")
def frame(context, href, height):
    """
    Inclusion tag for embedding HTML content from another URL.

    Example usage: {% frame context "/schwiki/MyPage/view/" 800 %}

    :param context: The current template context.
    :type context: dict
    :param href: The URL of the HTML content to be embedded.
    :type href: str
    :param height: The height of the iframe in pixels.
    :type height: int
    :return: A dictionary containing the rendered iframe attributes.
    :rtype: dict
    """
    return standard_dict(context, {"href": href, "height": height})


@inclusion_tag("widgets/subform.html")
def subform(context, name):
    """
    Inclusion tag for embedding another HTML form within the current form.

    Example usage: {% subform context "MyForm" %}

    :param context: The current template context.
    :type context: dict
    :param name: The name of the form to be embedded.
    :type name: str
    :return: A dictionary containing the rendered iframe attributes.
    :rtype: dict
    """
    return standard_dict(
        context,
        {
            "href": name,
        },
    )


@inclusion_tag("widgets/require.html")
def require(context, href):
    """
    Inclusion tag for loading JavaScript modules via RequireJS.

    Example usage: {% require context "myapp/my_script.js" %}

    :param context: The current template context.
    :type context: dict
    :param href: The path to the JavaScript module to be loaded.
    :type href: str
    :return: A dictionary containing the rendered script tag attributes.
    :rtype: dict
    """
    return {"href": mark_safe(href)}


def _process_content(context, href):
    if "user_agent" in context and context["user_agent"] == "webviewembeded":
        content_path = os.path.join("static", href)
        content = ""
        try:
            with default_storage.open(content_path, "r") as f:
                content = (
                    f.read()
                    .replace("<script", "<_script_")
                    .replace("</script>", "</_script_>")
                )

        except Exception:
            logger.warning("File not found: %s", href)
        return content
    return None


def generate_html_src(file_path):
    _, ext = os.path.splitext(file_path)
    ext = ext.lower().replace(".", "")

    mime_types = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "gif": "image/gif",
        "svg": "image/svg+xml",
        "webp": "image/webp",
        "bmp": "image/bmp",
        "ico": "image/x-icon",
    }

    mime_type = mime_types.get(ext, f"image/{ext}")

    try:
        with default_storage.open(file_path, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode("utf-8")
            return f"data:{mime_type};base64,{encoded_string}"
    except FileNotFoundError:
        logger.warning("File not found: %s", file_path)
        return ""


def _process_img_content(context, href):
    if "user_agent" in context and context["user_agent"] == "webviewembeded":
        # content_path = os.path.join("static", href)
        content = ""
        try:
            content = generate_html_src(href)

        except Exception:
            logger.warning("File not found: %s", href)
        return content
    return None


@inclusion_tag("widgets/module_link.html")
def module_link(context, href):
    """
    Inclusion tag for loading JavaScript modules via a HTML import link.

    Example usage: {% module_link context "myapp/my_module.js" %}

    :param context: The current template context.
    :type context: dict
    :param href: The path to the JavaScript module to be loaded.
    :type href: str
    :return: A dictionary containing the rendered script tag attributes.
    :rtype: dict
    """
    content = _process_content(context, href)
    if content != None:
        return {"href": mark_safe(href), "content": mark_safe(content)}
    else:
        return {"href": mark_safe(href), "content": None}


@inclusion_tag("widgets/img_link.html")
def img_link(context, href, class_name="img"):
    """
    Inclusion tag for loading image via a HTML img tag.

    Example usage: {% img "static/favicon.ico" "standard" %}

    :param context: The current template context.
    :type context: dict
    :param href: The path to the JavaScript module to be loaded.
    :type href: str
    :return: A dictionary containing the rendered script tag attributes.
    :rtype: dict
    """
    content = _process_img_content(context, href)
    if content != None:
        return {
            "href": mark_safe(href),
            "class_name": mark_safe(class_name),
            "content": mark_safe(content),
        }
    else:
        return {
            "href": mark_safe(href),
            "class_name": mark_safe(class_name),
            "content": None,
        }


@inclusion_tag("widgets/jscript_link.html")
def jscript_link(context, href):
    """
    Inclusion tag for loading JavaScript modules via a script tag.

    Example usage: {% jscript_link context "myapp/my_script.js" %}

    :param context: The current template context.
    :type context: dict
    :param href: The path to the JavaScript module to be loaded.
    :type href: str
    :return: A dictionary containing the rendered script tag attributes.
    :rtype: dict
    """
    content = _process_content(context, href)
    if content != None:
        return {"href": mark_safe(href), "content": mark_safe(content)}
    else:
        return {"href": mark_safe(href), "content": None}


@inclusion_tag("widgets/css_link.html")
def css_link(context, href):
    """
    Inclusion tag for loading CSS modules via a style tag.

    Example usage: {% css_link context "myapp/my_style.css" %}

    :param context: The current template context.
    :type context: dict
    :param href: The path to the CSS module to be loaded.
    :type href: str
    :return: A dictionary containing the rendered script tag attributes.
    :rtype: dict
    """
    content = _process_content(context, href)
    if content != None:
        return standard_dict(context, {"href": href, "content": mark_safe(content)})
    else:
        return standard_dict(context, {"href": href, "content": None})


@inclusion_tag("widgets/link.html")
def link(context, href, rel, typ):
    """
    Inclusion tag for loading static content via a link tag.

    Example usage: {% link context "css/myapp/my_style.css" "stylesheet" "text/css" %}

    :param context: The current template context.
    :type context: dict
    :param href: The path to the static content to be loaded.
    :type href: str
    :param rel: The value of the 'rel' attribute of the link tag.
    :type rel: str
    :param typ: The value of the 'type' attribute of the link tag.
    :type typ: str
    :return: A dictionary containing the rendered link tag attributes.
    :rtype: dict
    """
    return standard_dict(
        context,
        {"href": settings.STATIC_URL + href, "rel": rel, "typ": typ, "content": None},
    )


@inclusion_tag("widgets/jscript.html")
def jscript(context, href):
    """
    Inclusion tag for loading static JavaScript content via a script tag.

    Example usage: {% jscript context "js/myapp/my_script.js" %}

    :param context: The current template context.
    :type context: dict
    :param href: The path to the JavaScript content to be loaded.
    :type href: str
    :return: A dictionary containing the rendered script tag content.
    :rtype: dict
    """

    content = _process_content(context, href)
    if content != None:
        return {"content": mark_safe(content)}
    else:
        return {"content": ""}


@inclusion_tag("widgets/component.html")
def component(context, href):
    """
    Inclusion tag for loading a widget component via a script tag.

    Example usage: {% component context "components/my_component.js" %}

    :param context: The current template context.
    :type context: dict
    :param href: The path to the widget component to be loaded.
    :type href: str
    :return: A dictionary containing the rendered script tag content.
    :rtype: dict
    """

    content = _process_content(context, href)
    if content != None:
        return {"href": mark_safe(href), "content": mark_safe(content)}
    else:
        return {"href": mark_safe(href), "content": None}


# other tags


@register.simple_tag
def spec(format):
    """
    Replace { with {{, } with }}, [ with {% and ] with %} in the given format string.

    This is useful for using format strings with Django's template language.

    :param format: The format string to modify.
    :type format: str
    :return: The modified string
    :rtype: str
    """
    return (
        format.replace("{", "{{")
        .replace("}", "}}")
        .replace("[", "{%")
        .replace("]", "%}")
    )


@register.simple_tag(takes_context=True)
def include_wiki(context, wiki_str, from_wiki_page, path=None, only_header=True):
    """
    Simple tag to include wiki content in the template.

    This function retrieves content from a specified wiki page and
    embeds it within the template. It supports fetching only the header
    or the full content of the page. If the requested page or content
    is not available, it defaults to a wikified link.

    :param context: The current template context, which must contain the
                    'request' object to access the username.
    :type context: dict
    :param wiki_str: The wiki string identifier for the content to be included.
    :type wiki_str: str
    :param from_wiki_page: The source page object from which to retrieve the content.
    :param path: Optional. The path for generating links within the content.
    :type path: str or None
    :param only_header: Optional. If True, only the header of the content is included.
                        Defaults to True.
    :type only_header: bool
    :return: A safe string of the wiki content to be included in the template.
    :rtype: SafeText
    """

    ret = ""
    if "request" in context:
        username = context["request"].user.get_username()
        subpage = from_wiki_page.get_page_for_wiki(wiki_str, username)
    else:
        subpage = None
        username = None
    if username and subpage and subpage.content:
        if only_header:
            content = subpage.content.split("<div class='read_more'")[0]
        else:
            content = subpage.content

        ret += (
            "<div class='article-header'><div class='article-header-title'>"
            + subpage.get_href(path)
            + "</div>"
            + content
            + "</div>\n"
        )
    else:
        ret = wikify(
            "[[" + wiki_str + "]]",
            path,
            from_wiki_page.subject if from_wiki_page else None,
        )
    return mark_safe(ret)


@register.simple_tag(takes_context=True)
def markdown2html(context, markdown_str, path=None, section=None):
    """
    Simple tag to convert markdown to HTML in the template.

    This function uses the :func:`wikify` function to convert markdown to HTML and
    returns the result as a safe string to be embedded in the template.

    :param context: The current template context.
    :type context: dict
    :param markdown_str: The markdown string to be converted.
    :type markdown_str: str
    :param path: Optional. The path for generating links within the content.
    :type path: str or None
    :param section: Optional. The section of the wiki to link to.
    :type section: str or None
    :return: A safe string of the HTML content to be included in the template.
    :rtype: SafeText
    """
    return mark_safe(wikify(markdown_str, path, section))


@register.simple_tag(takes_context=True)
def subtemplate(context, template_string):
    """Render a subtemplate string in the current context.

    By default blocks ``{% load %}``, ``{% include %}``, ``{% extends %}``,
    and ``{% ssi %}`` to prevent SSTI through untrusted template code.
    Set ``SUBTEMPLATE_ALLOW_ALL_TAGS = True`` in settings to disable this
    restriction, e.g. when template fragments are sourced from admin-only
    database fields.
    """
    if not getattr(settings, "SUBTEMPLATE_ALLOW_ALL_TAGS", False):
        import re as _re

        _blocked = _re.compile(r"{%\s*(load|include|extends|ssi)\b")
        if _blocked.search(template_string):
            return mark_safe("")
    t = Template(template_string)
    return mark_safe(t.render(context))


def editable_base(context, name, title, url):
    if ":" in name:
        field_name, t = name.split(":")
    else:
        field_name = name
        t = "text"
    date_str = ""
    if "date" in t:
        t = "combodate"
        date_str = """ data-format="YYYY-MM-DD" data-viewformat="YYYY-MM-DD" data-template="YYYY-MM-DD" """
    t2 = title or ""
    oid = context["object"].id
    value = getattr(context["object"], field_name)
    return f"<a class='editable autoopen' data-name='{field_name}' data-type='{t}' data-pk='{oid}' data-url='{url.format(**locals())}' data-title='{t2}' href='#' {date_str}> {value} </a>"


@register.simple_tag(takes_context=True)
def editable(context, name, title="", url=None):
    """
    Simple tag to render a editable field in the current context.

    This tag allows you to render a editable field (e.g. a snippet of HTML)
    in the current context, without having to define a separate template file.

    :param context: The current template context.
    :type context: dict
    :param name: The name of the field to be rendered. If the field is a date
                 field, the name can be in the form "name:date" to indicate
                 that the field should be rendered as a date combodate.
    :type name: str
    :param title: The title of the field to be rendered.
    :type title: str, optional
    :param url: The URL to load the editable field from. If the URL is not
                provided, the editable field will be loaded from the
                default URL "../../../{oid}/{field_name}/editable/editor/".
                If the URL is provided, it will be appended to the default
                URL.
    :type url: str, optional
    :return: A safe string of the rendered editable field.
    :rtype: SafeText
    """
    if url and not url.startswith("+"):
        url2 = url
    else:
        url2 = "../../../{oid}/{field_name}/editable/editor/"
        if url:
            url2 += url[1:]

    return mark_safe(editable_base(context, name, title, url2))


@register.simple_tag(takes_context=True)
def td_editable(context, name, title=""):
    """
    Simple tag to render an editable table cell in the current context.

    This tag checks if the context indicates a standard web browser and
    renders an editable field within a table cell accordingly. If the
    context does not indicate a standard web browser, it renders the
    field value directly in the table cell.

    :param context: The current template context that provides information
                    about the environment and object properties.
    :type context: dict
    :param name: The name of the field to be rendered within the table cell.
    :type name: str
    :param title: Optional. The title of the field to be rendered. Defaults to an empty string.
    :type title: str
    :return: A safe string of the rendered table cell with the editable field or value.
    :rtype: SafeText
    """

    if context["standard_web_browser"]:
        url = context["table_path"] + "{oid}/{field_name}/editable/editor/"
        return mark_safe(f"<td>{editable_base(context, name, title, url)}</td>")
    else:
        ret = "<td>{}</td>".format(getattr(context["object"], name))
        return mark_safe(ret)


@inclusion_tag("widgets/svg_standard_style.html")
def svg_standard_style(
    context,
):
    """
    Inclusion tag to render SVG standard styles in the template.

    This tag includes the SVG standard style template to ensure consistent
    styling across SVG elements within the rendered content.

    :param context: The current template context.
    :type context: dict
    :return: A dictionary for rendering the SVG standard style template.
    :rtype: dict
    """

    return {}


@register.simple_tag(takes_context=True)
def id_num(context, name, sorting=False):
    """
    Simple tag to render the id_num column in the table.

    This tag renders the id_num column in the table. If the context does not
    indicate a standard web browser or the document type is set to "json",
    it renders the object count and per page value. If sorting is enabled,
    it renders the sorted column.

    :param context: The current template context that provides information
                    about the environment and object properties.
    :type context: dict
    :param name: The name of the field to be rendered.
    :type name: str
    :param sorting: Optional. Indicates whether sorting is enabled. Defaults to False.
    :type sorting: bool
    :return: A safe string of the rendered id_num column.
    :rtype: SafeText
    """
    if not context["standard_web_browser"] or (
        "doc_type" in context and context["doc_type"] == "json"
    ):
        if "paginator" in context:
            return (
                name
                + ":"
                + str(context["paginator"].per_page)
                + "/"
                + str(context["paginator"].count)
            )
    if sorting or ("sort" in context and context["sort"]):
        return sorted_column(context, "id", name)
    else:
        return name


@inclusion_tag("widgets/ok_cancel.html")
def ok_cancel(context):
    """
    Inclusion tag to render OK and Cancel buttons in the template.

    This tag includes the OK and Cancel buttons template to provide standard
    functionality for form submissions and cancellations within the rendered
    content.

    :param context: The current template context.
    :type context: dict
    :return: A dictionary for rendering the OK and Cancel buttons template.
    :rtype: dict
    """
    return standard_dict(context, {})


@inclusion_tag("widgets/paginator.html")
def paginator(context):
    """
    Inclusion tag to render a paginator widget in the template.

    This tag includes the paginator widget template to provide pagination
    functionality within the rendered content.

    :param context: The current template context.
    :type context: dict
    :return: A flattened context dictionary for rendering the paginator widget.
    :rtype: dict
    """

    return context.flatten()


@inclusion_tag("widgets/sorted_column.html")
def sorted_column(context, name, description):
    """
    Inclusion tag to render a sorted column header in the template.

    This tag includes the sorted column header template to provide standard
    sorting functionality within the rendered content.

    :param context: The current template context.
    :type context: dict
    :param name: The name of the field to be rendered.
    :type name: str
    :param description: A description of the field to be rendered.
    :type description: str
    :return: A dictionary for rendering the sorted column header template.
    :rtype: dict
    """
    ret = standard_dict(context, {})
    ret["column_name"] = name
    ret["column_description"] = description
    return ret


@lru_cache(maxsize=64)
def _get_comboselect_template():
    """Return the (cached) fixed template used to render a combo select."""
    return Template(
        """
            {% load exsyntax %}
            <div class="form-group group_choicefield form-floating">
                <select class="select_combo form-select" name="{{ name }}"
                        data-rel-name="{{ data_rel_name }}" src="{{ src }}">
                        <option disabled selected value />
                        {{ output }}
                </select>
                <label class="form-label control-label float-left">
                    {{ label }}
                </label>
            </div>
        """
    )


class ComboSelect(Node):
    def __init__(self, nodelist, field_or_field_name, param):
        self.nodelist = nodelist
        self.field_or_field_name = field_or_field_name
        self.param = param

    def render(self, context):
        output = self.nodelist.render(context).strip()
        field_or_field_name = template.Variable(self.field_or_field_name).resolve(
            context
        )
        label = ""
        if isinstance(field_or_field_name, str):
            name = field_or_field_name
        else:
            name = field_or_field_name.name
            label = field_or_field_name.label

        values = {key: val.resolve(context) for key, val in self.param.items()}
        if "label" in values:
            label = values["label"]
        else:
            if not label:
                label = name
        data_rel_name = values["data_rel_name"] if "data_rel_name" in values else ""
        src = values["src"] if "src" in values else ""

        # The values are passed as template context rather than interpolated
        # into the template source, so a field name or label containing
        # {% / {{ cannot inject template syntax (server-side template injection).
        # The pre-rendered nodelist output is injected as-is so that the
        # <option> elements keep their markup.
        c = {}
        for layer in context.dicts:
            c.update(layer)
        c.update(
            name=name,
            label=label,
            data_rel_name=data_rel_name,
            src=src,
            output=mark_safe(output),
        )
        return _get_comboselect_template().render(Context(c))


@register.tag
def comboselect(parser, token):
    """
    Template tag to render a combo select widget in the template.

    This tag parses the template tokens and generates a ComboSelect node that
    renders a select tag with dynamic options and attributes in the template.

    :param parser: The template parser instance.
    :type parser: django.template.base.Parser
    :param token: The template token containing tag contents.
    :type token: django.template.base.Token
    :return: A ComboSelect node that renders the combo select widget.
    :rtype: ComboSelect
    """

    bits = token.split_contents()
    remaining_bits = bits[2:]
    extra_context = token_kwargs(remaining_bits, parser)
    parm = token.split_contents()
    nodelist = parser.parse("endcomboselect")
    parser.delete_first_token()
    return ComboSelect(nodelist, bits[1], extra_context)


class HtmlWidgetNode(template.Node):
    def __init__(self, template_name, var, name, nodelist, extra_context=None):
        self.nodelist = nodelist
        self.template_name = template_name
        self.extra_context = extra_context or {}
        if name:
            self.extra_context[name] = var

    def __repr__(self):
        return "<HtmlWidgetNode>"

    def render(self, context):
        values = {key: val.resolve(context) for key, val in self.extra_context.items()}

        # The pushed layer must always be popped, otherwise an exception in the
        # body below leaks these values into the rest of the render.
        context.update(values)
        try:
            data = self.nodelist.render(context)
            data = (
                data.replace("[%]", "%")
                .replace("[{", "{{")
                .replace("}]", "}}")
                .replace("[%", "{%")
                .replace("%]", "%}")
            )
            id = context["id"]
            class_name = context["class"]

            context["template_name"] = "widgets/html_widgets/" + class_name + ".html"
            def_param = ""
            if "width" in context:
                def_param = def_param + "width='{}' ".format(context["width"])
                with contextlib.suppress(Exception):
                    context["width"] = int(context["width"]) - 10
            if "height" in context:
                def_param = def_param + "height='{}' ".format(context["height"])
                with contextlib.suppress(Exception):
                    context["height"] = int(context["height"]) - 10
            context["def_param"] = def_param

            t = Template(data)
            tdata = t.render(context)

            template = get_template(self.template_name)

            context_dict = {}
            for c in context.dicts:
                context_dict.update(c)
            context_dict["data"] = tdata

            output = template.render(context_dict)
        finally:
            context.pop()

        return mark_safe(output)


@register.tag("widget")
def do_html_widget(parser, token):
    """
    Template tag to render a HTML widget in the template.

    This tag parses the template tokens and generates a HtmlWidgetNode that
    renders a HTML widget with dynamic attributes in the template.

    :param parser: The template parser instance.
    :type parser: django.template.base.Parser
    :param token: The template token containing tag contents.
    :type token: django.template.base.Token
    :return: A HtmlWidgetNode that renders the HTML widget.
    :rtype: HtmlWidgetNode
    """
    bits = token.split_contents()
    remaining_bits = bits[1:]
    extra_context = token_kwargs(remaining_bits, parser)
    if not extra_context:
        raise TemplateSyntaxError(
            f"{bits[0]!r} expected at least one variable assignment"
        )
    if "id" not in extra_context or "class" not in extra_context:
        raise TemplateSyntaxError("id and class parameters are required")
    if remaining_bits:
        raise TemplateSyntaxError(
            f"{bits[0]!r} received an invalid token: {remaining_bits[0]!r}"
        )
    nodelist = parser.parse(("endwidget",))
    parser.delete_first_token()
    return HtmlWidgetNode(
        "widgets/widget.html", None, None, nodelist, extra_context=extra_context
    )


def _safe_path(base, *path_tab):
    """Join path segments and verify the result stays within base directory.

    Args:
        base: Directory the result must stay inside.
        *path_tab: Path segments to join onto ``base``.

    Returns:
        str: The normalised, verified path.

    Raises:
        ValueError: If the result escapes ``base``.
    """
    base = os.path.normpath(base)
    full = os.path.normpath(os.path.join(base, *path_tab))
    # commonpath compares whole path components, so a sibling directory whose
    # name merely shares a prefix (e.g. /srv/static_evil for base /srv/static)
    # is rejected. A plain startswith() prefix match would accept it.
    if os.path.commonpath([base, full]) != base:
        raise ValueError(f"Path traversal detected: {path_tab}")
    return full


@lru_cache(maxsize=256)
def _read_icon_file(path):
    path_tab = path.split("/")
    with open(_safe_path(settings.STATIC_ROOT, *path_tab), encoding="utf-8") as f:
        return f.read()


@lru_cache(maxsize=256)
def _read_user_icon_file(path):
    path_tab = path.split("/")
    with open(_safe_path(settings.MEDIA_ROOT, *path_tab), encoding="utf-8") as f:
        return f.read()


def _to_b64(href):
    content_path = _safe_path(settings.STATIC_ROOT, href)
    bcontent = ""
    try:
        with open(content_path, "rb") as f:
            content = f.read()
            bcontent = b64encode(content).decode("utf-8")
    except (FileNotFoundError, OSError, ValueError):
        logger.warning("file: %s doesn't exist", content_path)
    return bcontent


@register.simple_tag(takes_context=False)
def to_b64(href):
    """
    Return content of file as base64 encoded string.

    :param href: relative path to file in static directory
    :return: base64 encoded string
    """
    return _to_b64(href)


@register.simple_tag(takes_context=True)
def icon(context, class_str, width=None, height=None):
    """
    Generate an HTML icon element based on a class string.

    This function processes the given class string to determine the type of icon
    to render. It supports various icon formats, including FontAwesome, Bootstrap
    Icons, SVG, and PNG. The rendered icon can be customized with optional width
    and height attributes.

    :param context: The current template context, potentially containing the user agent.
    :type context: dict
    :param class_str: The class string indicating the icon type and identifier.
    :type class_str: str
    :param width: Optional width for the icon, defaults to None.
    :type width: int, optional
    :param height: Optional height for the icon, defaults to None.
    :type height: int, optional
    :return: A safe HTML string representing the icon element.
    :rtype: django.utils.safestring.SafeString
    """

    if class_str.startswith("fa://"):
        return format_html(
            "<i class='fa fa-{}'></i>", class_str[5:].replace(".png", "")
        )
    elif class_str.startswith("fa-"):
        return format_html("<i class='fa {}'></i>", class_str)
    elif class_str.startswith("bi-"):
        x = re.findall("bi-" + r"[\w-]+", class_str)
        if x:
            icon_name = x[0].replace("bi-", "")
            try:
                icon = _read_icon_file(
                    "icons/bootstrap-icons/icons/"
                    + icon_name.replace("--", "/")
                    + ".svg"
                )
            except (FileNotFoundError, OSError):
                return mark_safe("<i></i>")
            if width:
                icon = icon.replace('width="16"', f'width="{width}"').replace(
                    'height="16"', f'height="{height if height else width}"'
                )
            return mark_safe(f"<i>{icon}</i>")
    elif class_str.startswith("icon-"):
        x = re.findall("icon-" + r"[\w-]+", class_str)
        if x:
            icon_name = x[0].replace("icon-", "")
            try:
                icon = _read_user_icon_file(
                    "icons/" + icon_name.replace("--", "/") + ".svg"
                )
            except (FileNotFoundError, OSError):
                return mark_safe("<i></i>")
            return mark_safe(f"<i>{icon}</i>")
    elif class_str.startswith("svg-"):
        x = re.findall("svg-" + r"[\w-]+", class_str)
        if x:
            icon_name = x[0].replace("svg-", "")
            try:
                icon = _read_icon_file(
                    "icons/scalable/" + icon_name.replace("--", "/") + ".svg"
                )
            except (FileNotFoundError, OSError):
                return mark_safe("<i></i>")
            return mark_safe(f"<i>{icon}</i>")
    elif class_str.startswith("png://"):
        x = class_str[6:]
        x2 = x.split(" ", 1)
        src = mhref(f"/static/icons/22x22/{x2[0]}")
        if "user_agent" in context and context["user_agent"] == "webviewembeded":
            bcontent = _to_b64(src[8:])
            if len(x2) > 1:
                return mark_safe(
                    f"<img src='data:image/png;base64, {bcontent}' class='{x2[1]}'></img>"
                )
            else:
                return mark_safe(f"<img src='data:image/png;base64, {bcontent}'></img>")
        else:
            if len(x2) > 1:
                return mark_safe(f"<img src='{src}' class='{x2[1]}'></img>")
            else:
                return mark_safe(f"<img src='{src}'></img>")
    elif class_str.startswith("client://"):
        x = class_str[9:]
        x2 = x.split(" ", 1)
        src = mhref(f"/static/icons/22x22/{x2[0]}")
        if "user_agent" in context and context["user_agent"] == "webviewembeded":
            ext = src[8:].split(".")[-1]
            bcontent = _to_b64(src[8:])
            if len(x2) > 1:
                return mark_safe(
                    f"<img src='data:image/{ext};base64, {bcontent}' class='{x2[1]}'></img>"
                )
            else:
                return mark_safe(
                    f"<img src='data:image/{ext};base64, {bcontent}'></img>"
                )
        else:
            if len(x2) > 1:
                return mark_safe(f"<img src='{src}' class='{x2[1]}'></img>")
            else:
                return mark_safe(f"<img src='{src}'></img>")

    elif class_str.startswith("data:image/svg+xml"):
        x = class_str.split(",", 1)
        svg_code = x[1]
        return mark_safe(svg_code)
    elif "fa-" in class_str:
        return mark_safe(f"<i class='fa {class_str}'></i>")
    else:
        return mark_safe("<i class='fa fa-arrow-circle-right fa-lg'></i>")


class TemplateNameNode(Node):
    def __init__(self, template_name):
        self.name = template_name

    def render(self, context):
        return self.name


@register.tag
def show_template_name(parser, token):
    """
    Django template tag that returns the name of the current template.

    This tag can be used to display or log the name of the template
    being processed. It takes no arguments.

    Usage in a template:
        {% show_template_name %}

    Returns:
        TemplateNameNode: A node containing the template name.
    """

    return TemplateNameNode(parser.template_name)


class TreeNode(Node):
    def __init__(self, nodelist, param):
        self.nodelist = nodelist
        self.tree = param

    def __repr__(self):
        return f"<{self.__class__.__name__}>"

    def render(self, context):
        nodelist = (
            context["tree_template"] if "tree_template" in context else self.nodelist
        )

        tree = self.tree.resolve(context)

        if isinstance(tree, list):
            with context.push(
                {
                    "tree_element": "element_list",
                    "element_list": tree,
                    "tree_template": nodelist,
                }
            ):
                return nodelist.render(context)
        elif isinstance(tree, dict):
            with context.push(
                {
                    "tree_element": "element",
                    "element": tree,
                    "tree_template": nodelist,
                }
            ):
                return nodelist.render(context)
        else:
            with context.push(
                {
                    "tree_element": "object",
                    "object": tree,
                    "tree_template": nodelist,
                }
            ):
                return nodelist.render(context)


@register.tag("tree")
def do_tree(parser, token):
    """
    Template tag to render a tree widget in the template.

    This tag parses the template tokens and generates a TreeNode that
    renders a tree widget with dynamic attributes in the template.

    :param parser: The template parser instance.
    :type parser: django.template.base.Parser
    :param token: The template token containing tag contents.
    :type token: django.template.base.Token
    :return: A TreeNode that renders the tree widget.
    :rtype: TreeNode
    """
    parm = token.split_contents()
    nodelist = parser.parse("endtree")
    parser.delete_first_token()
    return TreeNode(nodelist, parser.compile_filter(parm[1]))


class RowDetailsNode(Node):
    def __init__(self, nodelist, vertical=False):
        self.nodelist = nodelist
        self.vertical = vertical

    def render(self, context):
        output = self.nodelist.render(context).replace("\n", ";")
        title_url_tab = []
        test = False
        for item in output.split(";"):
            item = item.strip()
            if ":" in item:
                title, url = item.split(":", 1)
                default = False
                perm = None
                if title.startswith("*"):
                    title = title[1:]
                    default = True
                if title.startswith("(") and ")" in title:
                    perm, title = title.split(")", 1)
                    perm = perm[1:]

                if perm is None or (
                    "perms" in context
                    and hasattr(context["perms"], "user")
                    and context["perms"].user.has_perm(perm)
                ):
                    if default and not test:
                        title_url_tab.append([title, url, True])
                        test = True
                    else:
                        title_url_tab.append([title, url, False])

        if not test and len(title_url_tab) > 0:
            title_url_tab[0][2] = True

        t = get_template("widgets/row_details.html")

        d = {}
        d.update(context.flatten())
        d["title_url_tab"] = title_url_tab
        if self.vertical:
            d["vertical"] = True
        else:
            d["vertical"] = False
        return t.render(d, request=d["request"])


@register.tag
def row_details(parser, token):
    """
    Template tag to render row details in a table.

    Example usage::

        {% row_details %}
            <a href="#">Action 1</a>
            <a href="#">Action 2</a>
        {% endrow_details %}

    :param nodelist: The list of nodes that this node will render.
    :type nodelist: django.template.base.NodeList
    :return: The rendered template for row details.
    :rtype: str
    """
    nodelist = parser.parse(("endrow_details",))
    parser.delete_first_token()
    return RowDetailsNode(nodelist, False)


@register.tag
def v_row_details(parser, token):
    """
    Template tag to render row details in a table.

    Example usage::

        {% v_row_details %}
            <a href="#">Action 1</a>
            <a href="#">Action 2</a>
        {% endv_row_details %}

    :param nodelist: The list of nodes that this node will render.
    :type nodelist: django.template.base.NodeList
    :return: The rendered template for row details.
    :rtype: str
    """
    nodelist = parser.parse(("endv_row_details",))
    parser.delete_first_token()
    return RowDetailsNode(nodelist, True)


class ModifyNode(Node):
    def __init__(self, nodelist, arg):
        self.nodelist = nodelist
        self.arg = arg

    def render(self, context):
        # pyquery is an optional dependency; import it here so that
        # {% load exsyntax %} keeps working when it is not installed.
        from pyquery import PyQuery as pq

        data = self.nodelist.render(context)
        d = pq(data)
        for key, v in self.arg.items():
            value = str(v)[1:-1]
            if key == "addclass":
                for item in value.split(";"):
                    if item:
                        x = item.split("=", 1)
                        p = d(x[0])
                        p.addClass(x[1])
            elif key == "removeclass":
                for item in value.split(";"):
                    if item:
                        x = item.split("=", 1)
                        p = d(x[0])
                        p.removeClass(x[1])
            elif key == "setattr":
                for item in value.split(";"):
                    if item:
                        x = item.split("=", 1)
                        xx = x[0].split(":", 1)
                        p = d(xx[0])
                        p.attr(xx[1], x[1])
            elif key == "remove":
                for item in value.split(";"):
                    if item:
                        d.remove(item)

        txt = d.html()

        for key, v in self.arg.items():
            value = str(v)[1:-1]
            if key == "replace":
                for item in value.split(";"):
                    if item:
                        x = item.split("/", 1)
                        txt = txt.replace(x[0], x[1])

        return txt


@register.tag
def modify(parser, token):
    """
    Template tag to modify a piece of rendered HTML.

    Example usage::

        {% modify addclass="div:myclass;span:myotherclass" %}
            <div>Hello <span>world</span>!</div>
        {% endmodify %}

    :param nodelist: The list of nodes that this node will render.
    :type nodelist: django.template.base.NodeList
    :param arg: A dictionary of arguments for the tag.
    :type arg: dict
    :return: The rendered template for the modification.
    :rtype: str
    """
    bits = token.split_contents()
    remaining_bits = bits[1:]
    arg = token_kwargs(remaining_bits, parser)
    if not arg:
        raise TemplateSyntaxError(
            f"{bits[0]!r} expected at least one variable assignment"
        )
    if remaining_bits:
        raise TemplateSyntaxError(
            f"{bits[0]!r} received an invalid token: {remaining_bits[0]!r}"
        )
    nodelist = parser.parse(("endmodify",))
    parser.delete_first_token()
    return ModifyNode(nodelist, arg=arg)


@register.simple_tag(takes_context=True)
def show_context(context):
    """
    Simple tag to show the context of the current template.

    This tag renders the string representation of the current template
    context.

    :param context: The current template context, which contains all the variables and data available to the template.
    :type context: django.template.Context
    :return: The string representation of the template context.
    :rtype: str
    """
    for key, value in context.flatten().items():
        print("key: ", key)
        print("value: ", value)
        print("")
    return str(context)


