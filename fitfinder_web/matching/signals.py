"""Keep the in-memory indexes in sync when a CV or job is saved or deleted in this process."""
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .index import candidate_index, job_index
from .models import Candidate, Job


@receiver(post_save, sender=Candidate)
def candidate_saved(sender, instance, **kwargs):
    candidate_index().upsert(instance)


@receiver(post_delete, sender=Candidate)
def candidate_deleted(sender, instance, **kwargs):
    candidate_index().remove(instance.pk)


@receiver(post_save, sender=Job)
def job_saved(sender, instance, **kwargs):
    job_index().upsert(instance)


@receiver(post_delete, sender=Job)
def job_deleted(sender, instance, **kwargs):
    job_index().remove(instance.pk)
