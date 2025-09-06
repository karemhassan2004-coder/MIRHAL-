// Interactive Map for Ride Booking - Mirhal Go
class MirhalMap {
    constructor() {
        this.map = null;
        this.pickupMarker = null;
        this.destinationMarker = null;
        this.routeControl = null;
        this.pickupLocation = null;
        this.destinationLocation = null;
    }

    // Initialize the map
    initMap(containerId) {
        // Default center on Cairo, Egypt
        this.map = L.map(containerId).setView([30.0444, 31.2357], 11);

        // Add OpenStreetMap tiles
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors',
            maxZoom: 18
        }).addTo(this.map);

        // Custom icons for pickup and destination
        this.pickupIcon = L.divIcon({
            className: 'custom-marker pickup-marker',
            html: '<div class="marker-icon pickup"><i class="fas fa-map-marker-alt"></i></div>',
            iconSize: [30, 40],
            iconAnchor: [15, 40]
        });

        this.destinationIcon = L.divIcon({
            className: 'custom-marker destination-marker',
            html: '<div class="marker-icon destination"><i class="fas fa-flag-checkered"></i></div>',
            iconSize: [30, 40],
            iconAnchor: [15, 40]
        });

        // Add click event listener
        this.map.on('click', (e) => this.onMapClick(e));

        // Try to get user's current location
        this.getCurrentLocation();
    }

    // Get user's current location
    getCurrentLocation() {
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(
                (position) => {
                    const lat = position.coords.latitude;
                    const lng = position.coords.longitude;
                    this.map.setView([lat, lng], 15);
                    
                    // Add a marker for current location
                    L.marker([lat, lng], {
                        icon: L.divIcon({
                            className: 'current-location-marker',
                            html: '<div class="marker-icon current"><i class="fas fa-dot-circle"></i></div>',
                            iconSize: [20, 20],
                            iconAnchor: [10, 10]
                        })
                    }).addTo(this.map).bindPopup('موقعك الحالي');
                },
                (error) => {
                    console.log('Location access denied or unavailable');
                }
            );
        }
    }

    // Handle map clicks
    onMapClick(e) {
        const { lat, lng } = e.latlng;
        
        if (!this.pickupLocation) {
            this.setPickupLocation(lat, lng);
        } else if (!this.destinationLocation) {
            this.setDestinationLocation(lat, lng);
        } else {
            // Reset and start over
            this.clearRoute();
            this.setPickupLocation(lat, lng);
        }
    }

    // Set pickup location
    setPickupLocation(lat, lng) {
        if (this.pickupMarker) {
            this.map.removeLayer(this.pickupMarker);
        }

        this.pickupLocation = { lat, lng };
        this.pickupMarker = L.marker([lat, lng], { icon: this.pickupIcon })
            .addTo(this.map)
            .bindPopup('نقطة الانطلاق');

        // Reverse geocoding to get address
        this.reverseGeocode(lat, lng, 'pickup');
        
        // Update UI
        this.updateLocationDisplay('pickup', lat, lng);
    }

    // Set destination location
    setDestinationLocation(lat, lng) {
        if (this.destinationMarker) {
            this.map.removeLayer(this.destinationMarker);
        }

        this.destinationLocation = { lat, lng };
        this.destinationMarker = L.marker([lat, lng], { icon: this.destinationIcon })
            .addTo(this.map)
            .bindPopup('الوجهة');

        // Reverse geocoding to get address
        this.reverseGeocode(lat, lng, 'destination');
        
        // Update UI
        this.updateLocationDisplay('destination', lat, lng);

        // Calculate route
        this.calculateRoute();
    }

    // Reverse geocoding to get address from coordinates
    async reverseGeocode(lat, lng, type) {
        try {
            const response = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}&accept-language=ar`);
            const data = await response.json();
            
            if (data && data.display_name) {
                const address = data.display_name;
                this.updateAddressDisplay(type, address);
            }
        } catch (error) {
            console.error('Reverse geocoding failed:', error);
        }
    }

    // Update location display in UI
    updateLocationDisplay(type, lat, lng) {
        const element = document.getElementById(`${type}-coords`);
        if (element) {
            element.textContent = `${lat.toFixed(6)}, ${lng.toFixed(6)}`;
        }
    }

    // Update address display in UI
    updateAddressDisplay(type, address) {
        const element = document.getElementById(`${type}-address`);
        if (element) {
            element.textContent = address;
        }
    }

    // Calculate route between pickup and destination
    calculateRoute() {
        if (!this.pickupLocation || !this.destinationLocation) return;

        // Remove existing route
        if (this.routeControl) {
            this.map.removeControl(this.routeControl);
        }

        // Add routing control
        this.routeControl = L.Routing.control({
            waypoints: [
                L.latLng(this.pickupLocation.lat, this.pickupLocation.lng),
                L.latLng(this.destinationLocation.lat, this.destinationLocation.lng)
            ],
            routeWhileDragging: false,
            addWaypoints: false,
            createMarker: () => null, // Don't create default markers
            lineOptions: {
                styles: [{ color: '#5D5CDE', weight: 4, opacity: 0.7 }]
            }
        }).addTo(this.map);

        // Listen for route found event
        this.routeControl.on('routesfound', (e) => {
            const routes = e.routes;
            const summary = routes[0].summary;
            
            // Update distance and time in UI
            this.updateRouteInfo(summary.totalDistance, summary.totalTime);
        });
    }

    // Update route information in UI
    updateRouteInfo(distance, time) {
        const distanceKm = (distance / 1000).toFixed(1);
        const timeMin = Math.round(time / 60);
        
        const distanceElement = document.getElementById('route-distance');
        const timeElement = document.getElementById('route-time');
        
        if (distanceElement) {
            distanceElement.textContent = `${distanceKm} كم`;
        }
        
        if (timeElement) {
            timeElement.textContent = `${timeMin} دقيقة`;
        }

        // Calculate estimated fare
        this.calculateFare(parseFloat(distanceKm), timeMin);
    }

    // Calculate estimated fare
    calculateFare(distanceKm, timeMin) {
        // Basic fare calculation (can be customized)
        const baseFare = 10; // Base fare in EGP
        const perKmRate = 3; // Rate per km in EGP
        const perMinRate = 0.5; // Rate per minute in EGP
        
        const estimatedFare = baseFare + (distanceKm * perKmRate) + (timeMin * perMinRate);
        
        const fareElement = document.getElementById('estimated-fare');
        if (fareElement) {
            fareElement.textContent = `${Math.round(estimatedFare)} جنيه`;
        }
    }

    // Clear route and markers
    clearRoute() {
        if (this.routeControl) {
            this.map.removeControl(this.routeControl);
            this.routeControl = null;
        }
        
        if (this.pickupMarker) {
            this.map.removeLayer(this.pickupMarker);
            this.pickupMarker = null;
        }
        
        if (this.destinationMarker) {
            this.map.removeLayer(this.destinationMarker);
            this.destinationMarker = null;
        }
        
        this.pickupLocation = null;
        this.destinationLocation = null;
        
        // Clear UI displays
        ['pickup-coords', 'destination-coords', 'pickup-address', 'destination-address', 'route-distance', 'route-time', 'estimated-fare'].forEach(id => {
            const element = document.getElementById(id);
            if (element) element.textContent = '';
        });
    }

    // Search for location by name
    async searchLocation(query) {
        try {
            const response = await fetch(`https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(query)}&countrycodes=eg&limit=5&accept-language=ar`);
            const data = await response.json();
            
            return data.map(item => ({
                name: item.display_name,
                lat: parseFloat(item.lat),
                lng: parseFloat(item.lon)
            }));
        } catch (error) {
            console.error('Location search failed:', error);
            return [];
        }
    }

    // Set location from search results
    setLocationFromSearch(lat, lng, type) {
        if (type === 'pickup') {
            this.setPickupLocation(lat, lng);
        } else if (type === 'destination') {
            this.setDestinationLocation(lat, lng);
        }
        
        // Center map on the location
        this.map.setView([lat, lng], 15);
    }

    // Get ride request data
    getRideRequestData() {
        if (!this.pickupLocation || !this.destinationLocation) {
            return null;
        }

        return {
            pickup_location: {
                lat: this.pickupLocation.lat,
                lng: this.pickupLocation.lng,
                address: document.getElementById('pickup-address')?.textContent || ''
            },
            destination_location: {
                lat: this.destinationLocation.lat,
                lng: this.destinationLocation.lng,
                address: document.getElementById('destination-address')?.textContent || ''
            },
            distance_km: document.getElementById('route-distance')?.textContent || '',
            estimated_time: document.getElementById('route-time')?.textContent || '',
            estimated_fare: document.getElementById('estimated-fare')?.textContent || ''
        };
    }
}

// Global map instance
let mirhalMap = null;

// Initialize map when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Add CSS for custom markers
    const style = document.createElement('style');
    style.textContent = `
        .custom-marker {
            background: transparent;
            border: none;
        }
        
        .marker-icon {
            width: 30px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 50% 50% 50% 0;
            font-size: 16px;
            color: white;
            box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        }
        
        .marker-icon.pickup {
            background: #5D5CDE;
        }
        
        .marker-icon.destination {
            background: #10B981;
        }
        
        .marker-icon.current {
            background: #F59E0B;
            border-radius: 50%;
            width: 20px;
            height: 20px;
        }
        
        .leaflet-routing-container {
            display: none;
        }
    `;
    document.head.appendChild(style);
});

