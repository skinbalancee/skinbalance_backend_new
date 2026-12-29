import { MiddlewareConsumer, Module, NestModule } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { AppController } from './app.controller.js';
import { AuthModule } from './auth/auth.module.js';
import { ChatbotModule } from './chatbot/chatbot.module.js';
import { ClockModule } from './common/clock.service.js';
import { SimpleLoggerMiddleware } from './common/simple-logger.middleware.js';
import { DatabaseModule } from './database/database.module.js';
import { DietModule } from './diet/diet.module.js';
import { IngredientsModule } from './ingredients/ingredients.module.js';
import { ProductsModule } from './products/products.module.js';
import { RecommendationsModule } from './recommendations/recommendations.module.js';
import { RemindersModule } from './reminders/reminders.module.js';
import { ScansModule } from './scans/scans.module.js';
import { SleepModule } from './sleep/sleep.module.js';
import { UsersModule } from './users/users.module.js';
import { WaterModule } from './water/water.module.js';

@Module({
  imports: [
    ConfigModule.forRoot({ isGlobal: true }),
    TypeOrmModule.forRootAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (config: ConfigService) => ({
        type: 'postgres' as const,
        host: config.get<string>('DB_HOST', 'localhost'),
        port: config.get<number>('DB_PORT', 5433),
        username: config.get<string>('DB_USERNAME'),
        password: config.get<string>('DB_PASSWORD'),
        database: config.get<string>('DB_DATABASE'),
        autoLoadEntities: true,
        // uuid dibuat dengan gen_random_uuid() bawaan PostgreSQL 13+, jadi tidak perlu extension tambahan
        uuidExtension: 'pgcrypto' as const,
        installExtensions: false,
        // Tabel dibuat otomatis HANYA saat development; selain itu pakai migrasi (npm run migration:run).
        synchronize: config.get<string>('NODE_ENV') === 'development',
        logging: config.get<string>('DB_LOGGING') === 'true',
      }),
    }),
    ClockModule,
    AuthModule,
    UsersModule,
    ScansModule,
    ProductsModule,
    IngredientsModule,
    RecommendationsModule,
    RemindersModule,
    SleepModule,
    DietModule,
    WaterModule,
    ChatbotModule,
    DatabaseModule,
  ],
  controllers: [AppController],
})
export class AppModule implements NestModule {
  configure(consumer: MiddlewareConsumer) {
    consumer.apply(SimpleLoggerMiddleware).forRoutes('*');
  }
}
