# UNIHAN Dataset

The {term}`UNIHAN` dataset gives a {class}`cihai.core.Cihai` application its default character
lookup data: definitions, readings, variants, and related fields loaded through
{ref}`unihan-etl:index`.

## Bootstrapping

{meth}`~cihai.data.unihan.dataset.Unihan.bootstrap` downloads UNIHAN and imports it once. When a
cihai upgrade changes the fields,
{attr}`~cihai.data.unihan.dataset.Unihan.is_bootstrapped` is false for an existing database, and
the next bootstrap downloads UNIHAN again and rebuilds it.

```{eval-rst}
.. automodule:: cihai.data.unihan.bootstrap
    :members:
```

```{eval-rst}
.. autoclass:: cihai.data.unihan.dataset.Unihan
   :members:
   :inherited-members:
   :show-inheritance:
```

```{eval-rst}
.. automodule:: cihai.data.unihan.constants
   :members:
   :inherited-members:
   :show-inheritance:
```

## Variants plugin

The plugin turns a variant field into characters. `kJapaneseNewVariant` gives the modern Japanese
form of an old one, such as 乗 for 乘. `kJapaneseOldVariant` gives the old forms of a modern one,
such as 瓣, 辨, and 辯 for 弁.

```{eval-rst}
.. autoclass:: cihai.data.unihan.dataset.UnihanVariants
   :members:
   :inherited-members:
   :show-inheritance:
```
