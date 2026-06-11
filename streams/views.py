"""
streams.views — pages + the small JSON endpoints the broadcast page calls.

home       GET   /                       browse live + recent streams
create     G/P   /streams/new/           set up a stream (login required)
broadcast  GET   /streams/<id>/studio/   the streamer's studio (owner only)
watch      GET   /watch/<id>/            viewer page with player + chat
start/end  POST  fetch() endpoints used by studio buttons
dashboard  GET   /streams/mine/          streamer's history & stats
"""
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import StreamForm
from .models import Stream


def home(request):
    live = Stream.objects.filter(status=Stream.Status.LIVE).select_related(
        "streamer__profile")
    recent = (Stream.objects.filter(status=Stream.Status.ENDED)
              .select_related("streamer__profile")[:8])
    return render(request, "streams/home.html", {"live_streams": live,
                                                 "recent_streams": recent})


@login_required
def create(request):
    form = StreamForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        stream = form.save(commit=False)
        stream.streamer = request.user
        stream.save()
        return redirect("streams:broadcast", stream_id=stream.id)
    return render(request, "streams/create.html", {"form": form})


@login_required
def broadcast(request, stream_id):
    """The studio. Only the owner may open it; a finished stream can't restart."""
    stream = get_object_or_404(Stream, id=stream_id)
    if stream.streamer != request.user:
        return HttpResponseForbidden("This is not your stream.")
    if stream.status == Stream.Status.ENDED:
        return redirect("streams:watch", stream_id=stream.id)
    return render(request, "streams/broadcast.html", {"stream": stream})


def watch(request, stream_id):
    stream = get_object_or_404(
        Stream.objects.select_related("streamer__profile"), id=stream_id)
    chat_messages = stream.messages.select_related("user__profile").order_by(
        "created_at")[:50]
    return render(request, "streams/watch.html",
                  {"stream": stream, "chat_messages": chat_messages})


# ── JSON endpoints (called with fetch() from the studio) ──────────────────
@login_required
@require_POST
def start_stream(request, stream_id):
    stream = get_object_or_404(Stream, id=stream_id, streamer=request.user)
    stream.go_live()
    return JsonResponse({"status": stream.status})


@login_required
@require_POST
def end_stream(request, stream_id):
    stream = get_object_or_404(Stream, id=stream_id, streamer=request.user)
    stream.end()
    return JsonResponse({"status": stream.status})


@login_required
def dashboard(request):
    my_streams = (request.user.streams
                  .annotate(message_count=Count("messages"))
                  .order_by("-created_at"))
    totals = {
        "streams": my_streams.count(),
        "live_now": my_streams.filter(status=Stream.Status.LIVE).count(),
        "peak": max((s.peak_viewers for s in my_streams), default=0),
    }
    return render(request, "streams/dashboard.html",
                  {"my_streams": my_streams, "totals": totals})
