import { MigrationInterface, QueryRunner } from "typeorm";

export class InitialSchema1797423271687 implements MigrationInterface {
    name = 'InitialSchema1797423271687'

    public async up(queryRunner: QueryRunner): Promise<void> {
        await queryRunner.query(`CREATE TABLE "users" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "name" character varying(100) NOT NULL, "email" character varying(150) NOT NULL, "password_hash" character varying(100) NOT NULL, "age" integer, "gender" character varying(20), "created_at" TIMESTAMP NOT NULL DEFAULT now(), "updated_at" TIMESTAMP NOT NULL DEFAULT now(), CONSTRAINT "UQ_97672ac88f789774dd47f7c8be3" UNIQUE ("email"), CONSTRAINT "PK_a3ffb1c0c8416b9fc6f907b7433" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE TABLE "diet_logs" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "user_id" uuid NOT NULL, "date" date NOT NULL, "meal_time" character varying(20) NOT NULL, "note" character varying(255) NOT NULL, "created_at" TIMESTAMP NOT NULL DEFAULT now(), CONSTRAINT "PK_8c935447d2548aecff0c143821c" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE INDEX "IDX_3c4daa2e7f01c4a7e25934bf64" ON "diet_logs"  ("user_id") `);
        await queryRunner.query(`CREATE INDEX "IDX_a9e5830befa21adac9b3b4c001" ON "diet_logs"  ("date") `);
        await queryRunner.query(`CREATE TABLE "ingredient_targets" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "ingredient_id" uuid NOT NULL, "kind" character varying(20) NOT NULL, "target" character varying(50) NOT NULL, "rank" integer NOT NULL DEFAULT '0', CONSTRAINT "UQ_4c535323693e17bc37c5856cac1" UNIQUE ("ingredient_id", "kind", "target"), CONSTRAINT "PK_ba43f3ea978d2ef07df69ec7f45" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE INDEX "IDX_0d2e5bb0aeab2a7f34f5ec279b" ON "ingredient_targets"  ("kind") `);
        await queryRunner.query(`CREATE TABLE "ingredients" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "name" character varying(100) NOT NULL, "benefit" text NOT NULL, "note" text NOT NULL, "sort_order" integer NOT NULL DEFAULT '0', CONSTRAINT "UQ_a955029b22ff66ae9fef2e161f8" UNIQUE ("name"), CONSTRAINT "PK_9240185c8a5507251c9f15e0649" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE TABLE "products" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "brand" character varying(100) NOT NULL, "name" character varying(255) NOT NULL, "type" character varying(30) NOT NULL, "skin_type" character varying(20) NOT NULL, "concern" character varying(30) NOT NULL, "active_ingredient" character varying(100) NOT NULL, "size" character varying(30) NOT NULL, "release_year" integer NOT NULL, "shopee_url" text, "image_url" text, "ingredient_id" uuid, "created_at" TIMESTAMP NOT NULL DEFAULT now(), "updated_at" TIMESTAMP NOT NULL DEFAULT now(), CONSTRAINT "UQ_4c9fb58de893725258746385e16" UNIQUE ("name"), CONSTRAINT "PK_0806c755e0aca124e67c0cf6d7d" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE INDEX "IDX_d5662d5ea5da62fc54b0f12a46" ON "products"  ("type") `);
        await queryRunner.query(`CREATE INDEX "IDX_d69a80bc48d2c8af95a90c1597" ON "products"  ("skin_type") `);
        await queryRunner.query(`CREATE INDEX "IDX_934fccf2c4da321c65e114e45f" ON "products"  ("concern") `);
        await queryRunner.query(`CREATE TABLE "reminders" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "user_id" uuid NOT NULL, "key" character varying(20) NOT NULL, "title" character varying(100) NOT NULL, "subtitle" character varying(200) NOT NULL, "weekly" boolean NOT NULL DEFAULT false, "hour" integer NOT NULL, "minute" integer NOT NULL, "days" integer array NOT NULL, "enabled" boolean NOT NULL DEFAULT true, CONSTRAINT "UQ_0bc2d23eb5509b12b976604d220" UNIQUE ("user_id", "key"), CONSTRAINT "PK_38715fec7f634b72c6cf7ea4893" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE INDEX "IDX_586e0b8e419125be507701cee2" ON "reminders"  ("user_id") `);
        await queryRunner.query(`CREATE TABLE "scans" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "user_id" uuid NOT NULL, "skin_type" character varying(20) NOT NULL, "problems" text array NOT NULL DEFAULT '{}', "age" integer, "image_file" character varying(100), "analyzer" character varying(20) NOT NULL DEFAULT 'mock', "created_at" TIMESTAMP NOT NULL DEFAULT now(), CONSTRAINT "PK_41156c08314b9e541c1cb18c588" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE INDEX "IDX_b1d041293c86a1bfbd15c55938" ON "scans"  ("user_id") `);
        await queryRunner.query(`CREATE INDEX "IDX_fd5a1474797f39e58fcbdccc48" ON "scans"  ("created_at") `);
        await queryRunner.query(`CREATE TABLE "sleep_logs" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "user_id" uuid NOT NULL, "date" date NOT NULL, "hours" numeric(4,1) NOT NULL, "quality" character varying(10) NOT NULL, "created_at" TIMESTAMP NOT NULL DEFAULT now(), CONSTRAINT "UQ_743fc240de2e462266e6cd94121" UNIQUE ("user_id", "date"), CONSTRAINT "PK_7710714630369daaab54791b7a6" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE INDEX "IDX_28c64c268a3b78937fb16896de" ON "sleep_logs"  ("user_id") `);
        await queryRunner.query(`CREATE TABLE "water_logs" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "user_id" uuid NOT NULL, "date" date NOT NULL, "glasses" integer NOT NULL DEFAULT '0', CONSTRAINT "UQ_8eabe7e497d3e47e38ac303dd05" UNIQUE ("user_id", "date"), CONSTRAINT "PK_7793241dc433ad0ac30ec9a906e" PRIMARY KEY ("id"))`);
        await queryRunner.query(`CREATE INDEX "IDX_2042e6d9e9f0b0178f12e27afe" ON "water_logs"  ("user_id") `);
        await queryRunner.query(`ALTER TABLE "diet_logs" ADD CONSTRAINT "FK_3c4daa2e7f01c4a7e25934bf648" FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE NO ACTION`);
        await queryRunner.query(`ALTER TABLE "ingredient_targets" ADD CONSTRAINT "FK_0ee31d63aaf5de09d4465c4f0e7" FOREIGN KEY ("ingredient_id") REFERENCES "ingredients"("id") ON DELETE CASCADE ON UPDATE NO ACTION`);
        await queryRunner.query(`ALTER TABLE "products" ADD CONSTRAINT "FK_d707502078bde96cbac928cdcfc" FOREIGN KEY ("ingredient_id") REFERENCES "ingredients"("id") ON DELETE SET NULL ON UPDATE NO ACTION`);
        await queryRunner.query(`ALTER TABLE "reminders" ADD CONSTRAINT "FK_586e0b8e419125be507701cee2a" FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE NO ACTION`);
        await queryRunner.query(`ALTER TABLE "scans" ADD CONSTRAINT "FK_b1d041293c86a1bfbd15c559385" FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE NO ACTION`);
        await queryRunner.query(`ALTER TABLE "sleep_logs" ADD CONSTRAINT "FK_28c64c268a3b78937fb16896ded" FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE NO ACTION`);
        await queryRunner.query(`ALTER TABLE "water_logs" ADD CONSTRAINT "FK_2042e6d9e9f0b0178f12e27afe0" FOREIGN KEY ("user_id") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE NO ACTION`);
    }

    public async down(queryRunner: QueryRunner): Promise<void> {
        await queryRunner.query(`ALTER TABLE "water_logs" DROP CONSTRAINT "FK_2042e6d9e9f0b0178f12e27afe0"`);
        await queryRunner.query(`ALTER TABLE "sleep_logs" DROP CONSTRAINT "FK_28c64c268a3b78937fb16896ded"`);
        await queryRunner.query(`ALTER TABLE "scans" DROP CONSTRAINT "FK_b1d041293c86a1bfbd15c559385"`);
        await queryRunner.query(`ALTER TABLE "reminders" DROP CONSTRAINT "FK_586e0b8e419125be507701cee2a"`);
        await queryRunner.query(`ALTER TABLE "products" DROP CONSTRAINT "FK_d707502078bde96cbac928cdcfc"`);
        await queryRunner.query(`ALTER TABLE "ingredient_targets" DROP CONSTRAINT "FK_0ee31d63aaf5de09d4465c4f0e7"`);
        await queryRunner.query(`ALTER TABLE "diet_logs" DROP CONSTRAINT "FK_3c4daa2e7f01c4a7e25934bf648"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_2042e6d9e9f0b0178f12e27afe"`);
        await queryRunner.query(`DROP TABLE "water_logs"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_28c64c268a3b78937fb16896de"`);
        await queryRunner.query(`DROP TABLE "sleep_logs"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_fd5a1474797f39e58fcbdccc48"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_b1d041293c86a1bfbd15c55938"`);
        await queryRunner.query(`DROP TABLE "scans"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_586e0b8e419125be507701cee2"`);
        await queryRunner.query(`DROP TABLE "reminders"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_934fccf2c4da321c65e114e45f"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_d69a80bc48d2c8af95a90c1597"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_d5662d5ea5da62fc54b0f12a46"`);
        await queryRunner.query(`DROP TABLE "products"`);
        await queryRunner.query(`DROP TABLE "ingredients"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_0d2e5bb0aeab2a7f34f5ec279b"`);
        await queryRunner.query(`DROP TABLE "ingredient_targets"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_a9e5830befa21adac9b3b4c001"`);
        await queryRunner.query(`DROP INDEX "public"."IDX_3c4daa2e7f01c4a7e25934bf64"`);
        await queryRunner.query(`DROP TABLE "diet_logs"`);
        await queryRunner.query(`DROP TABLE "users"`);
    }

}
