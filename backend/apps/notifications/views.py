from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationSerializer


class NotificationQueryMixin:
    """Scope every notification query to the authenticated user."""

    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Notification.objects.filter(
            recipient=self.request.user
        ).select_related("application__job__company")


class NotificationListView(NotificationQueryMixin, generics.ListAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        is_read = self.request.query_params.get("is_read")
        if is_read in {"true", "false"}:
            queryset = queryset.filter(is_read=is_read == "true")
        return queryset


class NotificationUnreadCountView(NotificationQueryMixin, APIView):
    def get(self, request):
        unread_count = self.get_queryset().filter(is_read=False).count()
        return Response({"unread_count": unread_count})


class NotificationReadView(NotificationQueryMixin, APIView):
    def post(self, request, pk):
        notification = get_object_or_404(self.get_queryset(), pk=pk)
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(update_fields=("is_read", "read_at"))
        return Response(
            NotificationSerializer(notification).data,
            status=status.HTTP_200_OK,
        )


class NotificationReadAllView(NotificationQueryMixin, APIView):
    def post(self, request):
        updated = self.get_queryset().filter(is_read=False).update(
            is_read=True,
            read_at=timezone.now(),
        )
        return Response({"updated": updated, "unread_count": 0})
