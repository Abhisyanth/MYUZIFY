from django.contrib import admin

# Register your models here.
from .models import *

admin.site.register(Artist)
admin.site.register(Track)
admin.site.register(Playlist)
admin.site.register(PlaylistTrack)