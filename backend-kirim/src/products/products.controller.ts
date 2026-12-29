import { Controller, Get, Param, ParseUUIDPipe, Query } from '@nestjs/common';
import { ProductQueryDto } from './dto/product-query.dto.js';
import { ProductsService } from './products.service.js';

@Controller('products')
export class ProductsController {
  constructor(private readonly products: ProductsService) {}

  /** Katalog produk dengan pencarian dan filter. */
  @Get()
  search(@Query() query: ProductQueryDto) {
    return this.products.search(query);
  }

  @Get(':id')
  findOne(@Param('id', ParseUUIDPipe) id: string) {
    return this.products.findOne(id);
  }
}
