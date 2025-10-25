from django.db import models
from django.conf import settings  # Important: Use settings instead of importing User directly
from PIL import Image
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile
import sys


class Category(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(Product, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='products/')
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.image:
            img = Image.open(self.image)
            
            # Resize and crop to 800x800
            output_size = (800, 800)
            img.thumbnail(output_size, Image.Resampling.LANCZOS)
            
            # Create a new square image
            new_img = Image.new('RGB', output_size, (255, 255, 255))
            new_img.paste(img, ((output_size[0] - img.size[0]) // 2,
                                (output_size[1] - img.size[1]) // 2))
            
            # Save to BytesIO
            output = BytesIO()
            new_img.save(output, format='JPEG', quality=85)
            output.seek(0)
            
            # Replace the image field
            self.image = InMemoryUploadedFile(
                output, 'ImageField', f"{self.image.name.split('.')[0]}.jpg",
                'image/jpeg', sys.getsizeof(output), None
            )
        
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Image for {self.product.name}"


class UserProfile(models.Model):
    # FIXED: Use settings.AUTH_USER_MODEL instead of User
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    is_blocked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username