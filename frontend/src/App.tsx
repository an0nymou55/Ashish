// src/App.tsx
import React, { useEffect, useState, FormEvent } from 'react';
import axios from 'axios';
import LocationMap, { Location } from './LocationMap';
import './i18n';
import { useTranslation } from 'react-i18next';

// --- Types ---
interface Review {
  id: number;
  rating?: number;
  comment?: string;
  user_name?: string;
}

interface ClickedLocation extends Omit<Location, 'id'> {
  id?: number; // ✅ id is now optional to match Location type
  reviews: Review[];
  lat?: number;
  lng?: number;
}

const App: React.FC = () => {
  const { t, i18n } = useTranslation();

  // --- State ---
  const [locations, setLocations] = useState<Location[]>([]);
  const [selectedLocation, setSelectedLocation] = useState<ClickedLocation | null>(null);

  const [newRating, setNewRating] = useState<number>(5);
  const [newComment, setNewComment] = useState<string>('');
  const [newImage, setNewImage] = useState<File | null>(null);
  const [anonymous, setAnonymous] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  // --- Fetch locations ---
  useEffect(() => {
    fetchLocations();
  }, []);

  const fetchLocations = async () => {
    try {
      const res = await axios.get<Location[]>('http://127.0.0.1:5000/api/locations');
      setLocations(res.data);
    } catch {
      setError(t('Failed to fetch locations'));
    }
  };

  // --- Fetch reviews for a location ---
  const fetchReviewsForLocation = async (loc: Location) => {
    if (!loc.id) {
      setSelectedLocation({ ...loc, reviews: [] });
      return;
    }
    try {
      const res = await axios.get<Review[]>(`http://127.0.0.1:5000/api/locations/${loc.id}/reviews`);
      setSelectedLocation({ ...loc, reviews: res.data });
    } catch {
      setError(t('Failed to fetch reviews'));
      setSelectedLocation({ ...loc, reviews: [] });
    }
  };

  // --- Handle map click: fetch place name from backend ---
  const handleMapClick = async (lat: number, lng: number) => {
    setLoading(true);
    setError(null);

    try {
      // Call backend reverse geocode API
      const response = await axios.post('http://127.0.0.1:5000/api/reverse_geocode', {
        latitude: lat,
        longitude: lng,
      });

      const locationName = response.data.location_name || 'New place';

      setSelectedLocation({
        name: locationName,
        reviews: [],
        latitude: lat,
        longitude: lng,
      });

      setNewRating(5);
      setNewComment('');
      setAnonymous(false);
      setNewImage(null);
    } catch (error) {
      setError(t('Failed to fetch location name'));
      setSelectedLocation({
        name: 'New place',
        reviews: [],
        latitude: lat,
        longitude: lng,
      });
    } finally {
      setLoading(false);
    }
  };

  // --- Handle marker selection ---
  const handleSelectLocation = (loc: Location) => {
    fetchReviewsForLocation(loc);
  };

  // --- Submit new review / location ---
  const handleAddReview = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!selectedLocation) return;

    setLoading(true);
    setError(null);

    const form = new FormData();
    form.append('rating', newRating.toString());
    form.append('comment', newComment);
    form.append('anonymous', anonymous ? 'true' : 'false');

    if (newImage) form.append('image', newImage);

    try {
      if (!selectedLocation.id) {
        // New place
        form.append('name', selectedLocation.name || 'Unnamed place');
        form.append('latitude', (selectedLocation.latitude ?? 0).toString());
        form.append('longitude', (selectedLocation.longitude ?? 0).toString());

        await axios.post('http://127.0.0.1:5000/api/locations', form, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });

        alert(t('Place and review added successfully'));
        setSelectedLocation(null);
        await fetchLocations();
      } else {
        // Existing place
        await axios.post(`http://127.0.0.1:5000/api/locations/${selectedLocation.id}/reviews`, form);
        alert(t('Review added successfully'));
        fetchReviewsForLocation(selectedLocation);
      }

      // Reset form
      setNewComment('');
      setNewRating(5);
      setAnonymous(false);
      setNewImage(null);
    } catch {
      setError(t('Failed to add review'));
    } finally {
      setLoading(false);
    }
  };

  // --- Change language ---
  const changeLanguage = (lng: string) => {
    i18n.changeLanguage(lng);
  };

  return (
    <div style={{ padding: 20, maxWidth: 900, margin: 'auto', fontFamily: 'Arial, sans-serif' }}>
      <h1>{t('welcome') || 'Dementia-Friendly Places'}</h1>

      {/* Language selection */}
      <div style={{ marginBottom: 16 }}>
        <label>{t('selectLanguage') || 'Select language'}: </label>
        <select value={i18n.language} onChange={(e) => changeLanguage(e.target.value)}>
          <option value="en">English</option>
          <option value="ar">العربية</option>
          <option value="hi">हिन्दी</option>
          <option value="zh">中文</option>
          <option value="yue">粵語</option>
          <option value="vi">Tiếng Việt</option>
          <option value="pa">ਪੰਜਾਬੀ</option>
          <option value="tl">Tagalog</option>
          <option value="ne">नेपाली</option>
          <option value="el">Ελληνικά</option>
          <option value="ja">日本語</option>
        </select>
      </div>

      {/* Main layout */}
      <div style={{ display: 'flex', gap: 20, flexWrap: 'wrap' }}>
        <div style={{ flex: 1, minWidth: 300, maxWidth: 600 }}>
          <LocationMap
            locations={locations}
            onSelect={handleSelectLocation}
            onMapClick={(lat, lng) => handleMapClick(lat, lng)}
          />
        </div>

        <div style={{ width: 360, minWidth: 280 }}>
          {selectedLocation ? (
            <section>
              <h4>{selectedLocation.name}</h4>
              <div style={{ fontSize: 14, color: '#555', marginBottom: 10 }}>
                {selectedLocation.address || ''}
              </div>

              <div style={{ marginBottom: 10 }}>
                <strong>{t('Reviews')}</strong>
                <div style={{ maxHeight: 160, overflowY: 'auto', border: '1px solid #eee', padding: 8 }}>
                  {selectedLocation.reviews.length > 0 ? (
                    selectedLocation.reviews.map((r) => (
                      <div key={r.id} style={{ marginBottom: 8 }}>
                        <div>
                          <strong>{r.user_name || t('Anonymous')}</strong> — {r.rating ?? '-'}
                        </div>
                        <div>{r.comment}</div>
                      </div>
                    ))
                  ) : (
                    <div>{t('No reviews yet')}</div>
                  )}
                </div>
              </div>

              {/* Review form */}
              <form onSubmit={handleAddReview}>
                <div>
                  <label>{t('Your rating')}</label><br />
                  <input
                    type="number"
                    min={0}
                    max={5}
                    step={0.5}
                    value={newRating}
                    onChange={(e) => setNewRating(Number(e.target.value))}
                    required
                    style={{ width: '100%' }}
                  />
                </div>

                <div>
                  <label>{t('Your comment')}</label><br />
                  <textarea
                    rows={3}
                    value={newComment}
                    onChange={(e) => setNewComment(e.target.value)}
                    style={{ width: '100%' }}
                    required
                  />
                </div>

                <div>
                  <label>{t('Upload image')}</label><br />
                  <input
                    type="file"
                    accept="image/*"
                    onChange={(e) => setNewImage(e.target.files?.[0] ?? null)}
                  />
                </div>

                <div>
                  <label>
                    <input
                      type="checkbox"
                      checked={anonymous}
                      onChange={(e) => setAnonymous(e.target.checked)}
                    />
                    {t('Post anonymously')}
                  </label>
                </div>

                <button type="submit" disabled={loading} style={{ marginTop: 8 }}>
                  {selectedLocation.id ? t('Submit review') : t('Add place and review')}
                </button>
              </form>

              {error && <div style={{ color: 'red', marginTop: 10 }}>{error}</div>}
            </section>
          ) : (
            <div>{t('Click on the map to select a place')}</div>
          )}
        </div>
      </div>
    </div>
  );
};

export default App;
