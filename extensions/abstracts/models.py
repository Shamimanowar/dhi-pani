import uuid
from typing import List

from django.db import models


class BaseModel(models.Model):
    """
    Used in all the models as base
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True, blank=True, help_text='If this object is active', editable=False)

    objects = models.Manager()

    class Meta:
        abstract = True

    def __str__(self):
        return str(self.id)[-8:] if self.id else ""

    def data_fields(self) -> List[str]:
        fields = [ f.name for f in self.__class__._meta.fields ]
        omitted_keys = ['id', 'created_at', 'updated_at', 'is_active', ]
        return list(set(fields) - set(omitted_keys))

    def reset_data(self):
        fields = self.data_fields()
        for f in fields:
            setattr(self, f, None)
        self.save(update_fields=fields)

    def save_data_without_signals(self, f_name, data):
        if not hasattr(self, f_name):
            return

        if getattr(self, f_name) == data:
            return

        setattr(self, f_name, data)

        self._meta.auto_created = True
        self.save(update_fields=[f_name, ])
        self._meta.auto_created = False