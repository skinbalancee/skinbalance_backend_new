import { registerDecorator, ValidationOptions } from 'class-validator';
import { isValidYmd } from '../date.util.js';

/** Validasi string tanggal berformat YYYY-MM-DD yang benar-benar ada di kalender. */
export function IsYmdDate(options?: ValidationOptions) {
  return (object: object, propertyName: string) => {
    registerDecorator({
      name: 'isYmdDate',
      target: object.constructor,
      propertyName,
      options: {
        message: `${propertyName} harus berformat YYYY-MM-DD dan berupa tanggal yang valid`,
        ...options,
      },
      validator: {
        validate: (value: unknown) => typeof value === 'string' && isValidYmd(value),
      },
    });
  };
}
