import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import DetailView from '../views/DetailView.vue'
import ImageLicense from '../views/ImageLicense.vue'

const router = createRouter({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes: [
        {
            path: '/',
            name: 'home',
            component: HomeView
        },
        {
            path: '/image/:id',
            name: 'detail',
            component: DetailView
        },
        {
            path: '/image-license',
            name: 'image-license',
            component: ImageLicense
        }
    ]
})

export default router
